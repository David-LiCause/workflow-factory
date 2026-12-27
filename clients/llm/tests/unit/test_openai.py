import json
import logging
import sys
from types import SimpleNamespace
from typing import Generic, TypeVar

import httpx2
import openai
import pytest
from pydantic import BaseModel

from clients.llm import (
    LLM,
    ClaudeError,
    LLMError,
    Message,
    SearchError,
    SearchResult,
    Source,
    Usage,
    WebSearchUnsupportedError,
)

MODEL = "openai:gpt-6-luna"  # $0.10 and $0.50 per million input and output tokens
QUESTION = [Message(role="user", content="When did it open?")]


class _Item(BaseModel):
    name: str


class _FakeResponses:
    """Returns (or raises) the scripted replies in order, recording each request."""

    def __init__(self, *replies) -> None:
        self.replies = list(replies)
        self.requests: list[dict] = []

    def create(self, **kwargs):
        self.requests.append(kwargs)
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply


def _openai(*replies, model: str = MODEL):
    responses = _FakeResponses(*replies)
    return LLM(model, client=SimpleNamespace(responses=responses)), responses


def _ns(**fields):
    return SimpleNamespace(**fields)


def _text(text: str, *citations):
    return _ns(type="output_text", text=text, annotations=list(citations))


def _message(*content):
    return _ns(type="message", content=list(content))


def _cite(url: str, title: str = "A"):
    return _ns(type="url_citation", url=url, title=title, start_index=0, end_index=1)


def _search(status: str = "completed", action: str = "search"):
    return _ns(type="web_search_call", status=status, action=_ns(type=action))


def _reply(*output, status: str = "completed", reason: str | None = None):
    usage = _ns(
        input_tokens=1000,
        output_tokens=100,
        input_tokens_details=_ns(cached_tokens=0, cache_write_tokens=0),
    )
    return _ns(
        status=status,
        incomplete_details=_ns(reason=reason) if reason else None,
        error=None,
        output=list(output),
        usage=usage,
    )


def _said(text: str, **kwargs):
    return _reply(_ns(type="reasoning"), _message(_text(text)), **kwargs)


def test_openai_complete_returns_text():
    llm, fake = _openai(_said("hi"))
    reply = llm.complete([Message(role="system", content="be brief"), *QUESTION])
    assert reply == Message(role="assistant", content="hi")
    assert fake.requests == [
        {
            "model": "gpt-6-luna",
            "max_output_tokens": 16000,
            "store": False,
            "instructions": "be brief",
            "input": [{"role": "user", "content": "When did it open?"}],
        }
    ]
    assert llm.model == MODEL


def test_openai_structured_output_is_requested_and_parsed():
    llm, fake = _openai(_said('{"name": "parsed"}'))
    assert llm.complete_structured(QUESTION, _Item) == _Item(name="parsed")
    output_format = fake.requests[0]["text"]["format"]
    assert (output_format["type"], output_format["strict"]) == ("json_schema", True)
    assert output_format["name"] == "_Item"
    assert output_format["schema"]["additionalProperties"] is False
    assert output_format["schema"]["required"] == ["name"]


def test_openai_schema_name_is_made_valid():
    T = TypeVar("T")

    class Rows(BaseModel, Generic[T]):  # noqa: UP046  (Python 3.11)
        rows: list[T]

    llm, fake = _openai(_said('{"rows": []}'))
    llm.complete_structured(QUESTION, Rows[_Item])
    assert fake.requests[0]["text"]["format"]["name"] == "Rows__Item_"


def test_openai_structured_reply_with_no_text_raises():
    llm, _ = _openai(_reply())
    with pytest.raises(LLMError, match="no text"):
        llm.complete_structured(QUESTION, _Item)


def _ask(llm, method: str, usage: Usage | None = None):
    if method == "complete":
        return llm.complete(QUESTION, usage=usage)
    if method == "complete_structured":
        return llm.complete_structured(QUESTION, _Item, usage=usage)
    return llm.search(QUESTION, max_searches=2, usage=usage)


METHODS = ["complete", "complete_structured", "search"]

UNUSABLE = {
    "refusal": (_reply(_message(_ns(type="refusal", refusal="No."))), "declined"),
    "cut off": (_said("par", status="incomplete", reason="max_output_tokens"), "max_tokens"),
    "filtered": (_said("", status="incomplete", reason="content_filter"), "content_filter"),
    "failed": (_reply(status="failed"), "failed"),
}


@pytest.mark.parametrize("method", METHODS)
@pytest.mark.parametrize("kind", UNUSABLE)
def test_openai_unusable_reply_raises_after_recording_usage(method, kind):
    reply, match = UNUSABLE[kind]
    llm, _ = _openai(reply)
    usage = Usage()
    with pytest.raises(LLMError, match=match) as raised:
        _ask(llm, method, usage)
    assert not isinstance(raised.value, ClaudeError)
    assert usage.input_tokens == 1000
    assert usage.cost_usd > 0


def test_claude_error_is_an_llm_error():
    assert issubclass(ClaudeError, LLMError) and issubclass(LLMError, RuntimeError)


def test_openai_search_returns_the_answer_with_its_sources():
    cited = _cite("https://a.example")
    llm, fake = _openai(
        _reply(
            _message(_text("Let me search.")),
            _search(),
            _message(_text("It opened "), _text("in 1889.", cited, cited)),
        )
    )
    result = llm.search([Message(role="system", content="be brief"), *QUESTION], max_searches=3)
    assert result == SearchResult(
        answer="It opened in 1889.",
        sources=[Source(url="https://a.example", title="A", quoted_text="")],
        searches=1,
    )
    request = fake.requests[0]
    assert request["instructions"] == "be brief"
    assert request["tools"] == [{"type": "web_search"}]
    assert request["max_tool_calls"] == 3


def test_openai_search_with_no_results():
    llm, _ = _openai(_reply(_search(), _message(_text("I found nothing."))))
    assert llm.search(QUESTION, max_searches=1) == SearchResult(
        answer="I found nothing.", searches=1
    )


def test_openai_search_counts_only_searches_that_ran_and_reports_failures():
    llm, _ = _openai(
        _reply(
            _search(),
            _search(action="open_page"),
            _search(action="find_in_page"),
            _search("failed"),
            _search("failed", "open_page"),
            _search(),
            _message(_text("x")),
        )
    )
    usage = Usage()
    result = llm.search(QUESTION, max_searches=6, usage=usage)
    assert result.searches == usage.searches == 2
    assert result.errors == [
        SearchError(tool="web_search", code="failed"),
        SearchError(tool="web_fetch", code="failed"),
    ]
    assert usage.cost_usd == pytest.approx(0.02015)  # $0.02 in fees plus tokens


def test_openai_search_limit_covers_every_tool_call():
    llm, fake = _openai(_reply(_search(), _search(), _message(_text("x"))))
    result = llm.search(QUESTION, max_searches=2)
    assert fake.requests[0]["max_tool_calls"] == 2
    assert result.searches == 2
    assert len(fake.requests) == 1


@pytest.mark.parametrize("name", ["allowed_domains", "blocked_domains"])
def test_openai_search_passes_a_domain_filter(name):
    llm, fake = _openai(_reply(_message(_text("x"))))
    llm.search(QUESTION, max_searches=1, **{name: ["a.example"]})
    assert fake.requests[0]["tools"] == [{"type": "web_search", "filters": {name: ["a.example"]}}]


def test_openai_search_rejects_bad_arguments_without_calling():
    llm, fake = _openai()
    with pytest.raises(ValueError):
        llm.search(QUESTION, max_searches=0)
    assert fake.requests == []


def _bad_request(message: str) -> openai.BadRequestError:
    request = httpx2.Request("POST", "https://api.openai.com/v1/responses")
    response = httpx2.Response(400, request=request)
    return openai.BadRequestError(message, response=response, body=None)


def test_openai_model_without_web_search():
    llm, _ = _openai(_bad_request("Hosted tool 'web_search' is not supported with this model."))
    with pytest.raises(WebSearchUnsupportedError, match="gpt-6-luna"):
        llm.search(QUESTION, max_searches=1)


def test_openai_other_bad_requests_are_left_alone():
    llm, _ = _openai(_bad_request("max_output_tokens: too small"))
    with pytest.raises(openai.BadRequestError):
        llm.search(QUESTION, max_searches=1)


def test_openai_cost_counts_cached_tokens_at_their_rate():
    reply = _said("hi")
    reply.usage.input_tokens_details.cached_tokens = 500
    llm, _ = _openai(reply)
    usage = Usage()
    llm.complete(QUESTION, usage=usage)
    assert (usage.input_tokens, usage.output_tokens) == (1000, 100)
    # 500 at $0.10, 500 cached at $0.01 and 100 out at $0.50, per million
    assert usage.cost_usd == pytest.approx(0.000105)


def test_openai_unknown_model_counts_tokens_and_warns(caplog):
    llm, _ = _openai(_said("hi"), model="openai:no-such-model")
    usage = Usage()
    with caplog.at_level(logging.WARNING):
        llm.complete(QUESTION, usage=usage)
    assert (usage.input_tokens, usage.cost_usd) == (1000, 0.0)
    assert "no-such-model" in caplog.text


def test_openai_reads_replies_from_the_real_sdk():
    citation = {
        "type": "url_citation",
        "url": "https://a.example",
        "title": "A",
        "start_index": 0,
        "end_index": 5,
    }
    body = {
        "id": "resp_1",
        "object": "response",
        "created_at": 0,
        "model": "gpt-6-luna",
        "status": "completed",
        "output": [
            {
                "id": "ws_1",
                "type": "web_search_call",
                "status": "completed",
                "action": {"type": "search", "queries": ["a", "b"]},
            },
            {
                "id": "msg_1",
                "type": "message",
                "role": "assistant",
                "status": "completed",
                "content": [{"type": "output_text", "text": "1889.", "annotations": [citation]}],
            },
        ],
        "parallel_tool_calls": True,
        "tool_choice": "auto",
        "tools": [],
        "usage": {
            "input_tokens": 1000,
            "input_tokens_details": {"cached_tokens": 0, "cache_write_tokens": 0},
            "output_tokens": 100,
            "output_tokens_details": {"reasoning_tokens": 0},
            "total_tokens": 1100,
        },
    }
    transport = httpx2.MockTransport(lambda request: httpx2.Response(200, content=json.dumps(body)))
    sdk = openai.OpenAI(api_key="placeholder", http_client=httpx2.Client(transport=transport))
    usage = Usage()
    result = LLM(MODEL, client=sdk).search(QUESTION, max_searches=1, usage=usage)
    assert (result.answer, result.searches, usage.searches) == ("1889.", 1, 1)
    assert result.sources[0].url == "https://a.example"


# --- choosing the provider -------------------------------------------------------------------


def test_a_name_without_a_prefix_stays_claude():
    messages = _ns(
        create=lambda **kwargs: _ns(stop_reason="end_turn", content=[], usage=None),
    )
    llm = LLM("claude-haiku-5-5", client=_ns(messages=messages))
    assert llm.complete(QUESTION).content == ""


@pytest.mark.parametrize("model", ["gemni:flash", "claude:haiku", ":gpt-6-luna"])
def test_an_unknown_prefix_raises(model):
    with pytest.raises(ValueError, match="openai:"):
        LLM(model, client=_ns())


def test_a_provider_prefix_needs_a_model_name():
    with pytest.raises(ValueError, match="model name"):
        LLM("openai:", client=_ns())


@pytest.fixture
def clean_env(monkeypatch, tmp_path):
    """No real key, no stray .env and no price download."""
    monkeypatch.setenv("OPENAI_API_KEY", "placeholder")
    monkeypatch.delenv("OPENAI_API_KEY")  # restored (to unset) when the test ends
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("clients.llm.llm._start_price_updates", lambda: None)
    built: list[dict] = []
    monkeypatch.setattr(openai, "OpenAI", lambda **kwargs: built.append(kwargs) or _ns())
    return built


def test_openai_without_a_key_says_how_to_fix_it(clean_env):
    with pytest.raises(LLMError, match="OPENAI_API_KEY in .env"):
        LLM(MODEL)


def test_openai_passes_an_explicit_key_to_the_sdk(clean_env):
    LLM(MODEL, api_key="sk-explicit")
    assert clean_env == [{"api_key": "sk-explicit"}]


def test_openai_picks_up_a_key_from_dotenv(clean_env, tmp_path):
    (tmp_path / ".env").write_text("OPENAI_API_KEY=sk-from-dotenv\n")
    LLM(MODEL)
    assert clean_env == [{}]  # the SDK reads the env var itself


def test_openai_without_the_package_names_the_extra(clean_env, monkeypatch):
    monkeypatch.setitem(sys.modules, "openai", None)  # makes `import openai` fail
    with pytest.raises(ImportError, match="uv sync --extra openai"):
        LLM(MODEL)
