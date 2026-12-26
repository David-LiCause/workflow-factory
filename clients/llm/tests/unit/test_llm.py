import json
import logging
import os
from types import SimpleNamespace

import anthropic
import genai_prices
import httpx2
import pytest
from pydantic import BaseModel, ValidationError

from clients.llm import (
    LLM,
    ClaudeError,
    Message,
    SearchError,
    SearchResult,
    Source,
    Usage,
    WebSearchUnsupportedError,
)
from clients.llm import llm as llm_module
from clients.llm.tests.mock_llm import MockLLM


def test_mock_llm_returns_scripted_replies_in_order():
    llm = MockLLM(["first", Message(role="assistant", content="second")])
    assert llm.complete([Message(role="user", content="a")]).content == "first"
    assert llm.complete([Message(role="user", content="b")]).content == "second"
    assert len(llm.calls) == 2


class _Item(BaseModel):
    name: str


def test_mock_llm_structured_replies_accept_instances_dicts_and_errors():
    llm = MockLLM(structured_replies=[_Item(name="a"), {"name": "b"}, RuntimeError("boom")])
    assert llm.complete_structured([Message(role="user", content="x")], _Item).name == "a"
    assert llm.complete_structured([Message(role="user", content="x")], _Item) == _Item(name="b")
    with pytest.raises(RuntimeError):
        llm.complete_structured([Message(role="user", content="x")], _Item)
    assert len(llm.calls) == 3
    assert llm.model == "mock"


class _FakeMessages:
    def __init__(
        self,
        stop_reason: str = "end_turn",
        *,
        input_tokens: int = 1000,
        output_tokens: int = 100,
    ) -> None:
        self.stop_reason = stop_reason
        self.input_tokens = input_tokens
        self.output_tokens = output_tokens
        self.kwargs: dict = {}

    def create(self, **kwargs):
        self.kwargs = kwargs
        reply = '{"name": "parsed"}' if "output_config" in kwargs else "hi"
        return SimpleNamespace(
            stop_reason=self.stop_reason,
            content=[SimpleNamespace(type="text", text=reply)],
            usage=SimpleNamespace(input_tokens=self.input_tokens, output_tokens=self.output_tokens),
        )


def _claude(stop_reason: str = "end_turn", *, model: str = "some-model", **tokens):
    messages = _FakeMessages(stop_reason, **tokens)
    llm = LLM(model, client=SimpleNamespace(messages=messages))
    return llm, messages


def test_claude_complete_sends_system_separately():
    llm, fake = _claude()
    reply = llm.complete(
        [Message(role="system", content="be brief"), Message(role="user", content="hello")]
    )
    assert reply == Message(role="assistant", content="hi")
    assert fake.kwargs["model"] == "some-model"
    assert fake.kwargs["system"] == "be brief"
    assert fake.kwargs["messages"] == [{"role": "user", "content": "hello"}]


def test_claude_complete_structured_passes_schema_and_returns_parsed():
    llm, fake = _claude()
    result = llm.complete_structured([Message(role="user", content="hello")], _Item)
    assert result == _Item(name="parsed")
    assert fake.kwargs["output_config"] == {
        "format": {"type": "json_schema", "schema": anthropic.transform_schema(_Item)}
    }
    assert "system" not in fake.kwargs


@pytest.mark.parametrize("stop_reason", ["refusal", "max_tokens"])
def test_claude_raises_when_reply_is_unusable(stop_reason):
    llm, _ = _claude(stop_reason)
    with pytest.raises(ClaudeError):
        llm.complete_structured([Message(role="user", content="hello")], _Item)


def _ask(llm, method: str, usage: Usage | None = None):
    messages = [Message(role="user", content="hello")]
    if method == "complete":
        return llm.complete(messages, usage=usage)
    return llm.complete_structured(messages, _Item, usage=usage)


METHODS = ["complete", "complete_structured"]


@pytest.mark.parametrize("method", METHODS)
def test_usage_gets_tokens_and_cost(method):
    llm, _ = _claude(model="claude-haiku-5-5", input_tokens=1000, output_tokens=100)
    usage = Usage()
    _ask(llm, method, usage)
    assert (usage.input_tokens, usage.output_tokens) == (1000, 100)
    # $0.10 and $0.50 per million input and output tokens
    assert usage.cost_usd == pytest.approx(0.00015)


def test_two_calls_add_up_in_one_usage():
    llm, _ = _claude(model="claude-haiku-5-5", input_tokens=1000, output_tokens=100)
    usage = Usage()
    _ask(llm, "complete", usage)
    _ask(llm, "complete_structured", usage)
    assert (usage.input_tokens, usage.output_tokens) == (2000, 200)
    assert usage.cost_usd == pytest.approx(0.0003)


def test_haiku_costs_more_over_100k_input_tokens():
    llm, _ = _claude(model="claude-haiku-5-5", input_tokens=200_000, output_tokens=1000)
    usage = Usage()
    _ask(llm, "complete", usage)
    assert usage.cost_usd == pytest.approx(0.1025)


def test_each_request_is_priced_on_its_own():
    llm, _ = _claude(model="claude-haiku-5-5", input_tokens=60_000, output_tokens=0)
    usage = Usage()
    _ask(llm, "complete", usage)
    _ask(llm, "complete", usage)
    assert usage.cost_usd == pytest.approx(0.012)  # both under 100k, though 120k together


@pytest.mark.parametrize("method", METHODS)
def test_unknown_model_counts_tokens_and_warns(method, caplog):
    llm, _ = _claude(model="no-such-model")
    usage = Usage()
    with caplog.at_level(logging.WARNING):
        _ask(llm, method, usage)
    assert (usage.input_tokens, usage.output_tokens, usage.cost_usd) == (1000, 100, 0.0)
    assert "no-such-model" in caplog.text


@pytest.mark.parametrize("method", METHODS)
@pytest.mark.parametrize("stop_reason", ["refusal", "max_tokens"])
def test_usage_is_recorded_when_the_reply_is_unusable(method, stop_reason):
    llm, _ = _claude(stop_reason, model="claude-haiku-5-5")
    usage = Usage()
    with pytest.raises(ClaudeError):
        _ask(llm, method, usage)
    assert usage.input_tokens == 1000
    assert usage.cost_usd > 0


def test_default_model_has_a_price():
    usage = genai_prices.Usage(input_tokens=1000, output_tokens=1000)
    price = genai_prices.calc_price(usage, llm_module.DEFAULT_MODEL, provider_id="anthropic")
    assert price.total_price > 0


def _sdk_replying(text: str, stop_reason: str) -> anthropic.Anthropic:
    """The real SDK, answering from memory instead of the network."""
    body = {
        "id": "msg_1",
        "type": "message",
        "role": "assistant",
        "model": "claude-haiku-5-5",
        "content": [{"type": "text", "text": text}],
        "stop_reason": stop_reason,
        "stop_sequence": None,
        "usage": {"input_tokens": 1000, "output_tokens": 100},
    }
    transport = httpx2.MockTransport(lambda request: httpx2.Response(200, content=json.dumps(body)))
    return anthropic.Anthropic(
        api_key="placeholder", http_client=httpx2.Client(transport=transport)
    )


def test_a_cut_off_structured_reply_from_the_sdk_records_usage():
    llm = LLM(client=_sdk_replying('{"name": "par', "max_tokens"))
    usage = Usage()
    with pytest.raises(ClaudeError):
        _ask(llm, "complete_structured", usage)
    assert (usage.input_tokens, usage.output_tokens) == (1000, 100)


def test_a_structured_reply_that_does_not_fit_the_schema_raises_after_recording_usage():
    llm = LLM(client=_sdk_replying('{"other": 1}', "end_turn"))
    usage = Usage()
    with pytest.raises(ValidationError):
        _ask(llm, "complete_structured", usage)
    assert usage.input_tokens == 1000


class _FakeUpdatePrices:
    """Stands in for ``genai_prices.UpdatePrices``: records starts; downloads nothing."""

    started: list[tuple[tuple, dict]] = []

    def start(self, *args, **kwargs):
        _FakeUpdatePrices.started.append((args, kwargs))


@pytest.fixture
def price_updates(monkeypatch):
    _FakeUpdatePrices.started = []
    monkeypatch.setattr(genai_prices, "UpdatePrices", _FakeUpdatePrices)
    monkeypatch.setattr(llm_module, "_price_updates", None)
    return _FakeUpdatePrices.started


def test_price_download_starts_once_with_the_real_client(fake_sdk, price_updates):
    LLM()
    LLM()
    assert price_updates == [((), {})]  # once, and without wait=True


def test_price_download_does_not_start_for_a_passed_client(price_updates):
    _claude()
    assert price_updates == []


class _FakeAnthropic:
    """Stands in for ``anthropic.Anthropic``: records how it was built; no network."""

    instances: list["_FakeAnthropic"] = []

    def __init__(self, **kwargs):
        self.kwargs = kwargs
        self.env_key = os.environ.get("ANTHROPIC_API_KEY")
        self.messages = None
        _FakeAnthropic.instances.append(self)


@pytest.fixture
def fake_sdk(monkeypatch, tmp_path, price_updates):
    """No network, no real credentials, and an empty working dir (so no stray .env)."""
    _FakeAnthropic.instances = []
    monkeypatch.setattr(anthropic, "Anthropic", _FakeAnthropic)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "placeholder")
    monkeypatch.delenv("ANTHROPIC_API_KEY")  # restored (to unset) when the test ends
    monkeypatch.chdir(tmp_path)
    return _FakeAnthropic


def test_claude_passes_an_explicit_api_key_to_the_sdk(fake_sdk):
    LLM(api_key="sk-explicit")
    assert fake_sdk.instances[0].kwargs == {"api_key": "sk-explicit"}


def test_claude_picks_up_a_key_from_dotenv(fake_sdk, tmp_path):
    (tmp_path / ".env").write_text("ANTHROPIC_API_KEY=sk-from-dotenv\n")
    LLM()
    sdk = fake_sdk.instances[0]
    assert sdk.kwargs == {}  # the SDK reads the env var itself
    assert sdk.env_key == "sk-from-dotenv"


def test_claude_without_a_key_builds_the_client_without_api_key(fake_sdk):
    LLM()
    assert fake_sdk.instances[0].kwargs == {}  # SDK falls back to `ant auth login`


def _block(type: str, **fields):
    return SimpleNamespace(type=type, **fields)


def _text(text: str, *citations):
    return _block("text", text=text, citations=list(citations) or None)


def _cite(url: str, title: str, quoted: str):
    return _block("web_search_result_location", url=url, title=title, cited_text=quoted)


def _cite_page(quoted: str, index: int = 0, title: str = "A page"):
    return _block("char_location", document_index=index, document_title=title, cited_text=quoted)


def _call(name: str = "web_search"):
    return _block("server_tool_use", name=name)


def _results(*urls: str):
    found = [_block("web_search_result", url=url) for url in urls]
    return _block("web_search_tool_result", content=found)


def _failed(code: str, tool: str = "web_search"):
    error = _block(f"{tool}_tool_result_error", error_code=code)
    return _block(f"{tool}_tool_result", content=error)


def _page(url: str, text: str, title: str = "A page"):
    source = SimpleNamespace(type="text", data=text)
    document = _block("document", title=title, source=source)
    result = _block("web_fetch_result", url=url, content=document)
    return _block("web_fetch_tool_result", content=result)


def _reply(*content, stop_reason: str = "end_turn"):
    usage = SimpleNamespace(input_tokens=1000, output_tokens=100)
    return SimpleNamespace(stop_reason=stop_reason, content=list(content), usage=usage)


class _ScriptedMessages:
    """Returns (or raises) the scripted replies in order, recording each request."""

    def __init__(self, *replies) -> None:
        self.replies = list(replies)
        self.requests: list[dict] = []

    def create(self, **kwargs):
        self.requests.append(kwargs | {"messages": list(kwargs["messages"])})
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply


def _searcher(*replies, model: str = "claude-haiku-5-5"):
    messages = _ScriptedMessages(*replies)
    return LLM(model, client=SimpleNamespace(messages=messages)), messages


QUESTION = [Message(role="user", content="When did it open?")]


def test_search_returns_the_answer_with_its_sources():
    cited = _cite("https://a.example", "A", "Opened in 1889.")
    llm, fake = _searcher(
        _reply(
            _text("Let me search."),
            _call(),
            _results("https://a.example"),
            _text("It opened "),
            _text("in 1889.", cited, cited),
        )
    )
    result = llm.search([Message(role="system", content="be brief"), *QUESTION], max_searches=3)
    assert result == SearchResult(
        answer="It opened in 1889.",
        sources=[Source(url="https://a.example", title="A", quoted_text="Opened in 1889.")],
        searches=1,
    )
    request = fake.requests[0]
    assert request["system"] == "be brief"
    search_tool, fetch_tool = request["tools"]
    assert search_tool == {"type": "web_search_20250305", "name": "web_search", "max_uses": 3}
    assert fetch_tool["name"] == "web_fetch"
    assert fetch_tool["citations"] == {"enabled": True}
    assert fetch_tool["max_uses"] > 0
    assert fetch_tool["max_content_tokens"] > 0


def test_search_takes_the_url_of_a_quoted_page_from_the_fetch_result():
    llm, _ = _searcher(
        _reply(
            _page("https://other.example", "Something else.", "Other"),
            _page("https://a.example", "The tower opened in 1889."),
            _text("1889.", _cite_page("opened in 1889")),
        )
    )
    result = llm.search(QUESTION, max_searches=1)
    assert result.sources == [
        Source(url="https://a.example", title="A page", quoted_text="opened in 1889")
    ]


def test_search_with_no_results():
    llm, _ = _searcher(_reply(_call(), _results(), _text("I found nothing.")))
    result = llm.search(QUESTION, max_searches=1)
    assert result == SearchResult(answer="I found nothing.", searches=1)


def test_search_reports_failures_without_charging_for_them():
    llm, _ = _searcher(
        _reply(
            _call(),
            _failed("unavailable"),
            _call("web_fetch"),
            _failed("url_not_accessible", "web_fetch"),
            _text("I could not search."),
        )
    )
    usage = Usage()
    result = llm.search(QUESTION, max_searches=3, usage=usage)
    assert result.errors == [
        SearchError(tool="web_search", code="unavailable"),
        SearchError(tool="web_fetch", code="url_not_accessible"),
    ]
    assert result.searches == usage.searches == 0
    assert usage.cost_usd == pytest.approx(0.00015)  # tokens only


def test_search_cost_includes_the_fee_for_each_search():
    llm, _ = _searcher(_reply(_results(), _failed("unavailable"), _results(), _text("x")))
    usage = Usage()
    llm.search(QUESTION, max_searches=3, usage=usage)
    assert usage.searches == 2
    assert usage.cost_usd == pytest.approx(0.02015)  # $0.02 in fees plus tokens


def test_search_fees_are_counted_for_a_model_with_no_price():
    llm, _ = _searcher(_reply(_results(), _text("x")), model="no-such-model")
    usage = Usage()
    llm.search(QUESTION, max_searches=1, usage=usage)
    assert usage.cost_usd == pytest.approx(0.01)


def test_search_continues_a_paused_turn_under_one_search_limit():
    first = _reply(_results(), _call(), stop_reason="pause_turn")
    second = _reply(_results(), _text("Done.", _cite("https://a.example", "A", "q")))
    llm, fake = _searcher(first, second)
    usage = Usage()
    result = llm.search(QUESTION, max_searches=2, usage=usage)
    assert (result.answer, result.searches, usage.searches) == ("Done.", 2, 2)
    assert usage.input_tokens == 2000
    # The paused reply goes back unchanged, with the same tools: the API counts the turn's
    # earlier searches against max_uses.
    assert fake.requests[1]["messages"][-1] == {"role": "assistant", "content": first.content}
    assert fake.requests[1]["tools"] == fake.requests[0]["tools"]


def test_search_gives_up_on_a_turn_that_keeps_pausing():
    paused = [_reply(stop_reason="pause_turn") for _ in range(10)]
    llm, fake = _searcher(*paused)
    usage = Usage()
    with pytest.raises(ClaudeError, match="pause_turn"):
        llm.search(QUESTION, max_searches=1, usage=usage)
    assert len(fake.requests) == 6  # the request and 5 continuations
    assert usage.input_tokens == 6000


@pytest.mark.parametrize("stop_reason", ["refusal", "max_tokens"])
def test_search_records_usage_when_the_reply_is_unusable(stop_reason):
    llm, _ = _searcher(_reply(_results(), stop_reason=stop_reason))
    usage = Usage()
    with pytest.raises(ClaudeError):
        llm.search(QUESTION, max_searches=1, usage=usage)
    assert (usage.input_tokens, usage.searches) == (1000, 1)


@pytest.mark.parametrize("name", ["allowed_domains", "blocked_domains"])
def test_search_passes_a_domain_filter_to_both_tools(name):
    llm, fake = _searcher(_reply(_text("x")))
    llm.search(QUESTION, max_searches=1, **{name: ["a.example"]})
    assert [tool[name] for tool in fake.requests[0]["tools"]] == [["a.example"]] * 2


@pytest.mark.parametrize(
    "arguments",
    [
        {"max_searches": 1, "allowed_domains": ["a.example"], "blocked_domains": ["b.example"]},
        {"max_searches": 0},
    ],
)
def test_search_rejects_bad_arguments_without_calling_claude(arguments):
    llm, fake = _searcher()
    with pytest.raises(ValueError):
        llm.search(QUESTION, **arguments)
    assert fake.requests == []


def _bad_request(message: str) -> anthropic.BadRequestError:
    request = httpx2.Request("POST", "https://api.anthropic.com/v1/messages")
    response = httpx2.Response(400, request=request)
    return anthropic.BadRequestError(message, response=response, body=None)


@pytest.mark.parametrize(
    "message",
    [
        "'some-model' does not support tool types: web_search_20250305.",
        "Web search is not enabled for this organization.",
    ],
)
def test_search_raises_a_clear_error_when_web_search_is_unavailable(message):
    llm, _ = _searcher(_bad_request(message), model="some-model")
    with pytest.raises(WebSearchUnsupportedError, match="some-model"):
        llm.search(QUESTION, max_searches=1)


def test_search_leaves_other_bad_requests_alone():
    llm, _ = _searcher(_bad_request("max_tokens: must be at least 1"))
    with pytest.raises(anthropic.BadRequestError):
        llm.search(QUESTION, max_searches=1)


def test_search_reads_a_reply_from_the_real_sdk():
    result_block = {"type": "web_search_result", "url": "https://a.example", "title": "A"}
    citation = {
        "type": "web_search_result_location",
        "url": "https://a.example",
        "title": "A",
        "cited_text": "Opened in 1889.",
        "encrypted_index": "x",
    }
    content = [
        {"type": "server_tool_use", "id": "srvtoolu_1", "name": "web_search", "input": {}},
        {
            "type": "web_search_tool_result",
            "tool_use_id": "srvtoolu_1",
            "content": [result_block | {"encrypted_content": "x", "page_age": None}],
        },
        {"type": "text", "text": "1889.", "citations": [citation]},
    ]
    body = {
        "id": "msg_1",
        "type": "message",
        "role": "assistant",
        "model": "claude-haiku-5-5",
        "content": content,
        "stop_reason": "end_turn",
        "stop_sequence": None,
        "usage": {"input_tokens": 1000, "output_tokens": 100},
    }
    transport = httpx2.MockTransport(lambda request: httpx2.Response(200, content=json.dumps(body)))
    sdk = anthropic.Anthropic(api_key="placeholder", http_client=httpx2.Client(transport=transport))
    result = LLM(client=sdk).search(QUESTION, max_searches=1)
    assert (result.answer, result.searches) == ("1889.", 1)
    assert result.sources[0].url == "https://a.example"


def test_mock_llm_search_replies_accept_instances_and_errors():
    llm = MockLLM(search_replies=[SearchResult(answer="a", searches=2), RuntimeError("boom")])
    usage = Usage()
    assert llm.search(QUESTION, max_searches=3, usage=usage).answer == "a"
    assert usage.searches == 2
    with pytest.raises(RuntimeError):
        llm.search(QUESTION, max_searches=3, allowed_domains=["a.example"])
    assert llm.search_options == [
        {"max_searches": 3, "allowed_domains": None, "blocked_domains": None},
        {"max_searches": 3, "allowed_domains": ["a.example"], "blocked_domains": None},
    ]
