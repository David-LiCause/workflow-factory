import json
import sys
from types import SimpleNamespace

import httpx
import pytest
from google import genai
from google.genai import errors, types
from pydantic import BaseModel

from clients.llm import (
    LLM,
    LLMError,
    Message,
    SearchResult,
    Source,
    Usage,
    WebSearchUnsupportedError,
)

MODEL = "gemini:gemini-3.1-flash-lite"  # $0.25 and $1.50 per million input and output tokens
QUESTION = [Message(role="user", content="When did it open?")]
REDIRECT = "https://vertexaisearch.cloud.google.com/grounding-api-redirect/"


class _Item(BaseModel):
    name: str


class _FakeModels:
    """Returns (or raises) the scripted replies in order, recording each request."""

    def __init__(self, *replies) -> None:
        self.replies = list(replies)
        self.requests: list[dict] = []

    def generate_content(self, **kwargs):
        self.requests.append(kwargs)
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply


def _gemini(*replies, model: str = MODEL):
    models = _FakeModels(*replies)
    return LLM(model, client=SimpleNamespace(models=models)), models


def _ns(**fields):
    return SimpleNamespace(**fields)


def _reply(text: str = "", *, finish: str = "STOP", grounding=None):
    parts = [_ns(text="hmm", thought=True), _ns(text=text, thought=None)]
    candidate = _ns(content=_ns(parts=parts), finish_reason=finish, grounding_metadata=grounding)
    usage = _ns(
        prompt_token_count=800,
        tool_use_prompt_token_count=200,
        candidates_token_count=60,
        thoughts_token_count=40,
        cached_content_token_count=None,
    )
    return _ns(candidates=[candidate], prompt_feedback=None, usage_metadata=usage)


def _grounding(*pages, queries=("q",), cited=None):
    """``pages`` are (url, title); ``cited`` the chunk numbers the answer rests on."""
    cited = range(len(pages)) if cited is None else cited
    return _ns(
        web_search_queries=list(queries),
        grounding_chunks=[_ns(web=_ns(uri=url, title=title)) for url, title in pages],
        grounding_supports=[_ns(grounding_chunk_indices=[i]) for i in cited],
    )


@pytest.fixture(autouse=True)
def redirects(monkeypatch):
    """Google's redirector, faked: path -> page URL. No test touches the network."""
    pages: dict[str, str] = {}
    asked: list[str] = []

    def head(url, **kwargs):
        asked.append(url)
        target = pages.get(url.removeprefix(REDIRECT))
        if target is None:
            raise httpx.ConnectError("unreachable")
        return httpx.Response(302, headers={"location": target})

    monkeypatch.setattr(httpx, "head", head)
    return _ns(pages=pages, asked=asked)


def test_gemini_complete_returns_text_without_thoughts():
    llm, fake = _gemini(_reply("hi"))
    messages = [
        Message(role="system", content="be brief"),
        *QUESTION,
        Message(role="assistant", content="What?"),
        Message(role="user", content="The tower."),
    ]
    assert llm.complete(messages) == Message(role="assistant", content="hi")
    assert fake.requests == [
        {
            "model": "gemini-3.1-flash-lite",
            "contents": [
                {"role": "user", "parts": [{"text": "When did it open?"}]},
                {"role": "model", "parts": [{"text": "What?"}]},
                {"role": "user", "parts": [{"text": "The tower."}]},
            ],
            "config": {"max_output_tokens": 16000, "system_instruction": "be brief"},
        }
    ]
    assert llm.model == MODEL


def test_gemini_structured_output_is_requested_and_parsed():
    llm, fake = _gemini(_reply('{"name": "parsed"}'))
    assert llm.complete_structured(QUESTION, _Item) == _Item(name="parsed")
    config = fake.requests[0]["config"]
    assert config["response_mime_type"] == "application/json"
    assert config["response_json_schema"] == _Item.model_json_schema()


def test_gemini_structured_reply_with_no_text_raises():
    llm, _ = _gemini(_reply())
    with pytest.raises(LLMError, match="no text"):
        llm.complete_structured(QUESTION, _Item)


def test_gemini_search_returns_the_answer_with_the_cited_pages(redirects):
    redirects.pages["a"] = "https://a.example/page"
    grounding = _grounding(
        (REDIRECT + "a", "a.example"),
        (REDIRECT + "unused", "u.example"),
        (REDIRECT + "gone", "gone.example"),
        cited=[0, 2, 0],
    )
    llm, fake = _gemini(_reply("It opened in 1889.", grounding=grounding))
    result = llm.search([Message(role="system", content="be brief"), *QUESTION], max_searches=3)
    assert result == SearchResult(
        answer="It opened in 1889.",
        sources=[
            Source(url="https://a.example/page", title="a.example"),
            Source(url=REDIRECT + "gone", title="gone.example"),  # couldn't be resolved
        ],
        searches=1,
    )
    config = fake.requests[0]["config"]
    assert config["tools"] == [{"google_search": {}}]
    assert config["system_instruction"] == "be brief\n\nRun at most 3 web searches."
    assert redirects.asked == [REDIRECT + "a", REDIRECT + "gone"]


def test_gemini_search_only_asks_googles_redirector(redirects):
    llm, _ = _gemini(_reply("x", grounding=_grounding(("http://10.0.0.1/admin", "t"))))
    assert llm.search(QUESTION, max_searches=1).sources[0].url == "http://10.0.0.1/admin"
    assert redirects.asked == []


@pytest.mark.parametrize(
    "grounding",
    [None, _ns(web_search_queries=None, grounding_chunks=None, grounding_supports=None)],
)
def test_gemini_search_without_grounding_metadata_is_unsourced(grounding):
    llm, _ = _gemini(_reply("1889.", grounding=grounding))
    usage = Usage()
    assert llm.search(QUESTION, max_searches=1, usage=usage) == SearchResult(answer="1889.")
    assert usage.searches == 0


def test_gemini_search_over_the_limit_warns_and_charges_every_query():
    grounding = _grounding(queries=["a", "b", "b", "", "c"])
    llm, _ = _gemini(_reply("x", grounding=grounding))
    usage = Usage()
    result = llm.search(QUESTION, max_searches=2, usage=usage)
    assert result.searches == usage.searches == 3
    assert result.warnings == ["Gemini ran 3 searches, over max_searches=2"]
    # 1000 tokens in at $0.25 and 100 out at $1.50 per million, plus 3 queries at $0.014
    assert (usage.input_tokens, usage.output_tokens) == (1000, 100)
    assert usage.cost_usd == pytest.approx(0.0004 + 0.042)


@pytest.mark.parametrize(("queries", "fee"), [([], 0.0), (["a", "b"], 0.035)])
def test_gemini_2_5_is_charged_once_per_grounded_prompt(queries, fee):
    reply = _reply("x", grounding=_grounding(queries=queries))
    llm, _ = _gemini(reply, model="gemini:gemini-2.5-flash-lite")
    usage = Usage()
    llm.search(QUESTION, max_searches=2, usage=usage)
    # tokens at $0.10 and $0.40 per million
    assert usage.cost_usd == pytest.approx(0.00014 + fee)


@pytest.mark.parametrize("name", ["allowed_domains", "blocked_domains"])
def test_gemini_search_refuses_a_domain_filter_without_calling(name):
    llm, fake = _gemini()
    with pytest.raises(ValueError, match="domains"):
        llm.search(QUESTION, max_searches=1, **{name: ["a.example"]})
    assert fake.requests == []


def _blocked():
    reply = _reply()
    reply.candidates = None
    reply.prompt_feedback = _ns(block_reason=types.BlockedReason.SAFETY)
    return reply


UNUSABLE = {
    "blocked prompt": (_blocked(), "block_reason=SAFETY"),
    "blocked reply": (_reply(finish=types.FinishReason.SAFETY), "finish_reason=SAFETY"),
    "cut off": (_reply("par", finish=types.FinishReason.MAX_TOKENS), "max_tokens"),
}


def _ask(llm, method: str, usage: Usage):
    if method == "complete":
        return llm.complete(QUESTION, usage=usage)
    if method == "complete_structured":
        return llm.complete_structured(QUESTION, _Item, usage=usage)
    return llm.search(QUESTION, max_searches=2, usage=usage)


@pytest.mark.parametrize("method", ["complete", "complete_structured", "search"])
@pytest.mark.parametrize("kind", UNUSABLE)
def test_gemini_unusable_reply_raises_after_recording_usage(method, kind):
    reply, match = UNUSABLE[kind]
    llm, _ = _gemini(reply)
    usage = Usage()
    with pytest.raises(LLMError, match=match):
        _ask(llm, method, usage)
    assert usage.input_tokens == 1000
    assert usage.cost_usd > 0


def _bad_request(message: str) -> errors.ClientError:
    return errors.ClientError(400, {"error": {"message": message, "status": "INVALID_ARGUMENT"}})


def test_gemini_model_without_web_search():
    llm, _ = _gemini(_bad_request("Search as tool is not enabled for this model."))
    with pytest.raises(WebSearchUnsupportedError, match="gemini-3.1-flash-lite"):
        llm.search(QUESTION, max_searches=1)


def test_gemini_other_bad_requests_are_left_alone():
    llm, _ = _gemini(_bad_request("max_output_tokens: too small"))
    with pytest.raises(errors.ClientError):
        llm.search(QUESTION, max_searches=1)


def test_gemini_reads_replies_from_the_real_sdk():
    body = {
        "candidates": [
            {
                "content": {"role": "model", "parts": [{"text": "1889."}]},
                "finishReason": "STOP",
                "groundingMetadata": {
                    "webSearchQueries": ["a"],
                    "groundingChunks": [{"web": {"uri": "https://a.example", "title": "A"}}],
                    "groundingSupports": [{"groundingChunkIndices": [0]}],
                },
            }
        ],
        "usageMetadata": {"promptTokenCount": 1000, "candidatesTokenCount": 100},
    }
    transport = httpx.MockTransport(lambda request: httpx.Response(200, content=json.dumps(body)))
    sdk = genai.Client(
        api_key="placeholder",
        vertexai=False,
        http_options=types.HttpOptions(httpx_client=httpx.Client(transport=transport)),
    )
    usage = Usage()
    llm = LLM(MODEL, client=sdk)
    result = llm.search([Message(role="system", content="s"), *QUESTION], max_searches=1)
    assert (result.answer, result.searches) == ("1889.", 1)
    assert result.sources == [Source(url="https://a.example", title="A")]
    llm.complete(QUESTION, usage=usage)
    assert (usage.input_tokens, usage.output_tokens) == (1000, 100)


@pytest.fixture
def clean_env(monkeypatch, tmp_path):
    """No real key, no stray .env and no price download."""
    monkeypatch.setenv("GEMINI_API_KEY", "placeholder")
    monkeypatch.delenv("GEMINI_API_KEY")  # restored (to unset) when the test ends
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("clients.llm.llm._start_price_updates", lambda: None)
    built: list[dict] = []
    monkeypatch.setattr(genai, "Client", lambda **kwargs: built.append(kwargs) or _ns())
    return built


def test_gemini_without_a_key_says_how_to_fix_it(clean_env):
    with pytest.raises(LLMError, match="GEMINI_API_KEY in .env"):
        LLM(MODEL)


def test_gemini_uses_the_developer_api_with_the_key_from_dotenv(clean_env, tmp_path):
    (tmp_path / ".env").write_text("GEMINI_API_KEY=from-dotenv\n")
    LLM(MODEL)
    LLM(MODEL, api_key="explicit")
    assert clean_env == [
        {"api_key": "from-dotenv", "vertexai": False},
        {"api_key": "explicit", "vertexai": False},
    ]


def test_gemini_without_the_package_names_the_extra(clean_env, monkeypatch):
    monkeypatch.setitem(sys.modules, "google.genai", None)
    monkeypatch.delattr("google.genai")  # makes `from google import genai` fail
    with pytest.raises(ImportError, match="uv sync --extra gemini"):
        LLM(MODEL)
