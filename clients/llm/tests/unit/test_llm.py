"""Unit tests for LLM. Replies go through the real OpenAI SDK, with a fake transport."""

import json
import logging
import sys
from typing import Any, Generic, TypeVar

import httpx2
import openai
import pytest
from pydantic import BaseModel, Field, ValidationError

from clients.llm import (
    LLM,
    BudgetExceededError,
    LLMError,
    Message,
    SearchError,
    SearchResult,
    Source,
    Usage,
    WebSearchUnsupportedError,
)
from clients.llm.llm import DEFAULT_MODEL
from clients.llm.tests.mock_llm import MockLLM

CLAUDE = "anthropic/claude-haiku-5.5"
GPT = "openai/gpt-5.6-luna"
QUESTION = [Message(role="user", content="When did it open?")]


class _Item(BaseModel):
    name: str


# --- MockLLM ---------------------------------------------------------------------------------


def test_mock_llm_returns_scripted_replies_in_order():
    llm = MockLLM(["first", Message(role="assistant", content="second")])
    assert llm.complete([Message(role="user", content="a")]).content == "first"
    assert llm.complete([Message(role="user", content="b")]).content == "second"
    assert len(llm.calls) == 2


def test_mock_llm_structured_replies_accept_instances_dicts_and_errors():
    llm = MockLLM(structured_replies=[_Item(name="a"), {"name": "b"}, RuntimeError("boom")])
    assert llm.complete_structured(QUESTION, _Item).name == "a"
    assert llm.complete_structured(QUESTION, _Item) == _Item(name="b")
    with pytest.raises(RuntimeError):
        llm.complete_structured(QUESTION, _Item)
    assert len(llm.calls) == 3
    assert llm.model == "mock"


def test_mock_llm_search_returns_results_and_raises_errors():
    found = SearchResult(answer="1889", searches=2)
    llm = MockLLM(search_replies=[found, RuntimeError("boom")], cost_usd=0.5)
    usage = Usage()
    assert llm.search(QUESTION, max_searches=3, usage=usage) == found
    assert (usage.searches, usage.cost_usd) == (2, 0.5)
    assert llm.search_options[0]["max_searches"] == 3
    with pytest.raises(RuntimeError):
        llm.search(QUESTION, max_searches=3)


# --- a fake OpenRouter -----------------------------------------------------------------------


def _reply(*output: dict, status: str = "completed", searches: int = 0, **fields: Any) -> dict:
    return {
        "id": "resp_1",
        "object": "response",
        "created_at": 0,
        "model": CLAUDE,
        "status": status,
        "error": None,
        "incomplete_details": None,
        "output": list(output),
        "parallel_tool_calls": True,
        "tool_choice": "auto",
        "tools": [],
        "usage": {
            "input_tokens": 1000,
            "input_tokens_details": {"cached_tokens": 0, "cache_write_tokens": 0},
            "output_tokens": 100,
            "output_tokens_details": {"reasoning_tokens": 0},
            "total_tokens": 1100,
            "cost": 0.0125,
            "server_tool_use_details": {"web_search_requests": searches},
        },
        **fields,
    }


def _message(*parts: dict) -> dict:
    return {
        "id": "msg_1",
        "type": "message",
        "role": "assistant",
        "status": "completed",
        "content": list(parts),
    }


def _text(text: str, *citations: dict) -> dict:
    return {"type": "output_text", "text": text, "annotations": list(citations)}


def _cite(url: str, quote: str | None = "Opened in 1889.", **fields: Any) -> dict:
    cite = {"type": "url_citation", "url": url, "title": "A", "start_index": 0, "end_index": 0}
    return cite | ({"content": quote} if quote else {}) | fields


def _search(status: str = "completed", **fields: Any) -> dict:
    action = {"type": "search", "query": "q"}
    return {
        "id": "st_1",
        "type": "openrouter:web_search",
        "status": status,
        "action": action,
    } | fields


def _fetch(url: str, status: str = "completed", **fields: Any) -> dict:
    return {"id": "st_2", "type": "openrouter:web_fetch", "status": status, "url": url} | fields


def _said(text: str, **fields: Any) -> dict:
    return _reply(
        {"id": "rs_1", "type": "reasoning", "summary": []}, _message(_text(text)), **fields
    )


def _llm(*replies: dict | tuple[int, dict], model: str = CLAUDE) -> tuple[LLM, list[dict]]:
    """An LLM that gets ``replies`` in order, and the requests it sends. An error reply is its
    HTTP status and its ``error`` object."""
    left = list(replies)
    requests: list[dict] = []

    def answer(request: httpx2.Request) -> httpx2.Response:
        requests.append(json.loads(request.content))
        reply = left.pop(0)
        if isinstance(reply, tuple):
            return httpx2.Response(reply[0], json={"error": reply[1]})
        return httpx2.Response(200, json=reply)

    sdk = openai.OpenAI(
        api_key="placeholder",
        base_url="https://openrouter.example/api/v1",
        max_retries=0,
        http_client=httpx2.Client(transport=httpx2.MockTransport(answer)),
    )
    return LLM(model, client=sdk), requests


def _ask(llm: LLM, method: str, usage: Usage | None = None) -> Any:
    if method == "complete":
        return llm.complete(QUESTION, usage=usage)
    if method == "complete_structured":
        return llm.complete_structured(QUESTION, _Item, usage=usage)
    return llm.search(QUESTION, max_searches=2, usage=usage)


METHODS = ["complete", "complete_structured", "search"]


# --- text and structured replies -------------------------------------------------------------


def test_complete_returns_text():
    llm, requests = _llm(_said("hi"))
    reply = llm.complete([Message(role="system", content="be brief"), *QUESTION])
    assert reply == Message(role="assistant", content="hi")
    assert requests == [
        {
            "model": CLAUDE,
            "max_output_tokens": 16000,
            "store": False,
            "instructions": "be brief",
            "input": [{"role": "user", "content": "When did it open?"}],
            "provider": {"require_parameters": True, "only": ["anthropic"]},
        }
    ]
    assert llm.model == CLAUDE


def test_only_claude_is_limited_to_one_host():
    llm, requests = _llm(_said("hi"), model=GPT)
    llm.complete(QUESTION)
    assert requests[0]["provider"] == {"require_parameters": True}


def test_structured_output_is_requested_and_parsed():
    llm, requests = _llm(_said('{"name": "parsed"}'))
    assert llm.complete_structured(QUESTION, _Item) == _Item(name="parsed")
    output_format = requests[0]["text"]["format"]
    assert (output_format["type"], output_format["strict"]) == ("json_schema", True)
    assert output_format["name"] == "_Item"
    assert output_format["schema"]["additionalProperties"] is False
    assert output_format["schema"]["required"] == ["name"]


def test_schema_name_is_made_valid():
    T = TypeVar("T")

    class Rows(BaseModel, Generic[T]):  # noqa: UP046  (Python 3.11)
        rows: list[T]

    llm, requests = _llm(_said('{"rows": []}'))
    llm.complete_structured(QUESTION, Rows[_Item])
    assert requests[0]["text"]["format"]["name"] == "Rows__Item_"


def test_limits_are_also_written_in_the_descriptions():
    """Claude doesn't enforce them, so it has to read them."""

    class Score(BaseModel):
        value: float = Field(1, ge=0, le=1, description="How sure you are.")

    class Scores(BaseModel):
        scores: list[Score] = Field(max_length=5)
        pattern: str  # a field named like a limit isn't one

    llm, requests = _llm(_said('{"scores": [], "pattern": "x"}'))
    llm.complete_structured(QUESTION, Scores)
    schema = requests[0]["text"]["format"]["schema"]
    value = schema["$defs"]["Score"]["properties"]["value"]
    assert value["description"] == "How sure you are.\n\n{default: 1, maximum: 1, minimum: 0}"
    assert value["maximum"] == 1  # kept, for models that enforce it
    assert schema["properties"]["scores"]["description"] == "{maxItems: 5}"
    assert "description" not in schema["properties"]
    assert "description" not in schema["properties"]["pattern"]


def test_structured_reply_with_no_text_raises():
    llm, _ = _llm(_reply())
    with pytest.raises(LLMError, match="no text"):
        llm.complete_structured(QUESTION, _Item)


def test_structured_reply_that_breaks_the_schema_raises():
    llm, _ = _llm(_said('{"other": 1}'))
    with pytest.raises(ValidationError):
        llm.complete_structured(QUESTION, _Item)


# --- usage -----------------------------------------------------------------------------------


@pytest.mark.parametrize("method", METHODS)
def test_usage_gets_the_tokens_and_the_cost_charged(method):
    llm, _ = _llm(_said('{"name": "x"}'))
    usage = Usage()
    _ask(llm, method, usage)
    assert (usage.input_tokens, usage.output_tokens, usage.cost_usd) == (1000, 100, 0.0125)


def test_two_calls_add_up_in_one_usage():
    llm, _ = _llm(_said("a"), _said("b"))
    usage = Usage()
    llm.complete(QUESTION, usage=usage)
    llm.complete(QUESTION, usage=usage)
    assert (usage.input_tokens, usage.output_tokens, usage.cost_usd) == (2000, 200, 0.025)


def test_a_reply_without_a_cost_warns(caplog):
    reply = _said("hi")
    del reply["usage"]["cost"]
    llm, _ = _llm(reply)
    usage = Usage()
    with caplog.at_level(logging.WARNING):
        llm.complete(QUESTION, usage=usage)
    assert (usage.input_tokens, usage.cost_usd) == (1000, 0.0)
    assert CLAUDE in caplog.text


def test_a_reply_without_usage_is_accepted():
    llm, _ = _llm(_said("hi", usage=None))
    usage = Usage()
    assert llm.complete(QUESTION, usage=usage).content == "hi"
    assert usage == Usage()


# --- replies that can't be used, and errors --------------------------------------------------

UNUSABLE = {
    "refusal": (_reply(_message({"type": "refusal", "refusal": "No."})), "declined"),
    "cut off": (
        _said("par", status="incomplete", incomplete_details={"reason": "max_output_tokens"}),
        "raise max_tokens",
    ),
    "filtered": (
        _said("", status="incomplete", incomplete_details={"reason": "content_filter"}),
        "content_filter",
    ),
    "failed": (
        _reply(status="failed", error={"code": "server_error", "message": "Host is down"}),
        "Host is down",
    ),
}


@pytest.mark.parametrize("method", METHODS)
@pytest.mark.parametrize("kind", UNUSABLE)
def test_unusable_reply_raises_after_recording_usage(method, kind):
    reply, match = UNUSABLE[kind]
    llm, _ = _llm(reply)
    usage = Usage()
    with pytest.raises(LLMError, match=match):
        _ask(llm, method, usage)
    assert (usage.input_tokens, usage.cost_usd) == (1000, 0.0125)


# As in https://openrouter.ai/docs/api_reference/limits
KEY_LIMIT = {
    "code": 403,
    "message": "Key limit exceeded (daily limit). $1.00 of $1.00 used.",
    "metadata": {"limit_source": "openrouter_key_limit", "resets_at": "2026-12-31T00:00:00.000Z"},
}
NO_CREDITS = {
    "code": 402,
    "message": "Insufficient credits.",
    "metadata": {"limit_source": "openrouter_credits"},
}


@pytest.mark.parametrize("method", METHODS)
@pytest.mark.parametrize("error", [KEY_LIMIT, NO_CREDITS, {"code": 402, "message": "Pay up."}])
def test_spending_limit_raises_budget_exceeded(method, error):
    llm, requests = _llm((error["code"], error))
    with pytest.raises(BudgetExceededError, match=error["message"].split(".")[0].split("(")[0]):
        _ask(llm, method)
    assert len(requests) == 1


def test_budget_error_is_not_an_llm_error():
    """Workflows catch LLMError to skip one bad item. An empty budget has to stop them."""
    assert not issubclass(BudgetExceededError, LLMError)


@pytest.mark.parametrize(
    ("status", "error", "expected"),
    [
        (403, {"code": 403, "message": "Flagged by moderation"}, openai.PermissionDeniedError),
        (401, {"code": 401, "message": "No such key"}, openai.AuthenticationError),
        (400, {"code": 400, "message": "x is not a valid model ID"}, openai.BadRequestError),
        (
            402,
            {
                "code": 402,
                "message": "Wait for running requests",
                "metadata": {"limit_source": "openrouter_in_flight_budget"},
            },
            openai.APIStatusError,
        ),
    ],
)
def test_other_errors_are_left_alone(status, error, expected):
    llm, _ = _llm((status, error))
    with pytest.raises(expected):
        llm.complete(QUESTION)


# --- web search ------------------------------------------------------------------------------


def test_search_returns_the_answer_with_the_pages_it_quotes():
    cited = _cite("https://a.example")
    llm, requests = _llm(
        _reply(
            _message(_text("Let me search.")),
            _search(),
            _message(_text("It opened "), _text("in 1889.", cited, cited)),
            searches=1,
        )
    )
    usage = Usage()
    result = llm.search(
        [Message(role="system", content="be brief"), *QUESTION], max_searches=3, usage=usage
    )
    assert result == SearchResult(
        answer="It opened in 1889.",
        sources=[Source(url="https://a.example", title="A", quoted_text="Opened in 1889.")],
        searches=1,
    )
    assert usage.searches == 1
    assert requests[0]["instructions"] == "be brief"
    assert requests[0]["tools"] == [
        {"type": "openrouter:web_search", "parameters": {"engine": "native", "max_uses": 3}},
        {
            "type": "openrouter:web_fetch",
            "parameters": {"engine": "native", "max_uses": 5, "max_content_tokens": 20000},
        },
    ]


def test_other_models_use_search_engines_that_keep_the_limits():
    llm, requests = _llm(_reply(_message(_text("x"))), model=GPT)
    llm.search(QUESTION, max_searches=1)
    assert [tool["parameters"]["engine"] for tool in requests[0]["tools"]] == ["exa", "openrouter"]


def test_a_page_that_was_only_read_is_a_source_if_the_answer_links_it():
    read = {"uncited": True}
    llm, _ = _llm(
        _reply(
            _search(),
            _message(
                _text(
                    "In 1889 ([A](https://a.example/tower)).",
                    _cite("https://a.example/tower", "A long page", **read),
                    _cite("https://a.example", "Another page", **read),
                    _cite("https://b.example", "Not used", **read),
                )
            ),
            searches=1,
        )
    )
    result = llm.search(QUESTION, max_searches=1)
    assert result.sources == [Source(url="https://a.example/tower", title="A", quoted_text="")]


def test_an_opened_page_is_a_source_if_the_answer_links_it():
    llm, _ = _llm(
        _reply(
            _fetch("https://a.example/", title="Home"),
            _fetch("https://b.example/", title="Not used"),
            _message(_text("See https://a.example.")),
        )
    )
    result = llm.search(QUESTION, max_searches=1)
    assert result.sources == [Source(url="https://a.example/", title="Home")]


def test_a_quoted_page_is_listed_once_even_if_linked_too():
    url = "https://a.example/x"
    llm, _ = _llm(_reply(_fetch(url), _message(_text(f"See {url}", _cite(url)))))
    result = llm.search(QUESTION, max_searches=1)
    assert [s.quoted_text for s in result.sources] == ["Opened in 1889."]


def test_failed_searches_and_page_opens_are_reported():
    llm, _ = _llm(
        _reply(
            _search(),
            _search("failed"),
            _fetch("https://a.example", "incomplete", error="url_not_accessible"),
            _message(_text("x")),
            searches=1,
        )
    )
    result = llm.search(QUESTION, max_searches=1)
    assert result.searches == 1
    assert result.errors == [
        SearchError(tool="web_search", code="failed"),
        SearchError(tool="web_fetch", code="url_not_accessible"),
    ]


def test_search_passes_domain_filters_under_each_tools_name():
    llm, requests = _llm(_said("x"), _said("x"))
    llm.search(QUESTION, max_searches=1, allowed_domains=["a.example"])
    llm.search(QUESTION, max_searches=1, blocked_domains=["b.example"])
    allowed, blocked = ([t["parameters"] for t in r["tools"]] for r in requests)
    assert [p["allowed_domains"] for p in allowed] == [["a.example"], ["a.example"]]
    assert blocked[0]["excluded_domains"] == ["b.example"]
    assert blocked[1]["blocked_domains"] == ["b.example"]


@pytest.mark.parametrize(
    "options",
    [
        {"max_searches": 0},
        {"max_searches": 1, "allowed_domains": ["a"], "blocked_domains": ["b"]},
    ],
)
def test_search_rejects_bad_arguments_without_calling(options):
    llm, requests = _llm()
    with pytest.raises(ValueError):
        llm.search(QUESTION, **options)
    assert requests == []


def test_a_model_that_cannot_search():
    error = {"code": 404, "message": "No endpoints found that support tool use."}
    llm, _ = _llm((404, error), model="some/model")
    with pytest.raises(WebSearchUnsupportedError, match="some/model"):
        llm.search(QUESTION, max_searches=1)


# --- connecting ------------------------------------------------------------------------------


@pytest.mark.parametrize("model", ["claude-haiku-5-5", "openai:gpt-6-luna", "", "/x", "openai/"])
def test_a_name_that_is_not_openrouters_says_what_to_use(model):
    with pytest.raises(ValueError, match=DEFAULT_MODEL):
        LLM(model, client=object())


@pytest.fixture
def built(monkeypatch, tmp_path) -> list[dict]:
    """The arguments of each SDK client made, with no real key and no stray .env."""
    monkeypatch.setenv("OPENROUTER_API_KEY", "placeholder")
    monkeypatch.delenv("OPENROUTER_API_KEY")  # restored (to unset) when the test ends
    monkeypatch.chdir(tmp_path)
    made: list[dict] = []
    monkeypatch.setattr(openai, "OpenAI", lambda **kwargs: made.append(kwargs) or object())
    return made


def test_without_a_key_says_how_to_fix_it(built):
    with pytest.raises(LLMError, match="OPENROUTER_API_KEY in .env"):
        LLM()


def test_never_falls_back_to_another_key(built, monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-other")
    with pytest.raises(LLMError):
        LLM()
    assert built == []


def test_an_explicit_key_is_used(built):
    LLM(api_key="sk-explicit")
    assert built == [{"api_key": "sk-explicit", "base_url": "https://openrouter.ai/api/v1"}]


def test_picks_up_a_key_from_dotenv(built, tmp_path):
    (tmp_path / ".env").write_text("OPENROUTER_API_KEY=sk-from-dotenv\n")
    LLM()
    assert built[0]["api_key"] == "sk-from-dotenv"


def test_without_the_package_names_the_extra(built, monkeypatch):
    monkeypatch.setitem(sys.modules, "openai", None)  # makes `import openai` fail
    with pytest.raises(ImportError, match="uv sync --extra llm"):
        LLM()
