"""Unit tests for web_research: a fake LLM, no network or API keys."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from clients.llm import (
    BudgetExceededError,
    LLMError,
    SearchError,
    SearchResult,
    Source,
    WebSearchUnsupportedError,
)
from clients.llm.tests.mock_llm import MockLLM
from components.web_research import WebResearchInput, web_research

SOURCE = Source(url="https://example.com/tower", title="Tower", quoted_text="Opened in 1889.")


def research(reply: SearchResult | BaseException, **fields):
    llm = MockLLM(search_replies=[reply], input_tokens=100, output_tokens=20, cost_usd=0.05)
    result = web_research(WebResearchInput(question="When did it open?", **fields), llm=llm)
    return result, llm


def test_sourced_answer() -> None:
    result, llm = research(SearchResult(answer="1889.", sources=[SOURCE], searches=1))
    assert result.output.found
    assert result.output.answer == "1889."
    assert result.output.sources == [SOURCE]
    assert result.output.failure is None
    assert llm.search_options == [
        {"max_searches": 3, "allowed_domains": None, "blocked_domains": None}
    ]


def test_answer_without_sources_is_not_found() -> None:
    result, _ = research(SearchResult(answer="It was 1889.", searches=1))
    assert not result.output.found
    assert result.output.answer == ""
    assert "no sources" in result.output.failure


def test_no_results_is_not_found() -> None:
    result, _ = research(SearchResult(searches=1))
    assert not result.output.found
    assert result.output.failure


def test_model_reporting_no_answer_is_not_found_even_with_sources() -> None:
    reply = SearchResult(
        answer="NO_ANSWER_FOUND: nothing mentions that prize.", sources=[SOURCE], searches=2
    )
    result, _ = research(reply)
    assert not result.output.found
    assert result.output.answer == ""
    assert result.output.sources == []
    assert "nothing mentions that prize" in result.output.failure


def test_failed_search_is_not_found_with_the_code() -> None:
    reply = SearchResult(errors=[SearchError(tool="web_search", code="unavailable")])
    result, _ = research(reply)
    assert not result.output.found
    assert "unavailable" in result.output.failure
    assert result.metrics.service_calls == {}


def test_sourced_answer_survives_a_partial_failure() -> None:
    error = SearchError(tool="web_fetch", code="url_not_accessible")
    reply = SearchResult(answer="1889.", sources=[SOURCE], searches=1, errors=[error])
    result, _ = research(reply)
    assert result.output.found
    assert result.output.failure is None


def test_declined_or_unfinished_research_is_reported_with_its_cost() -> None:
    result, _ = research(LLMError("The model declined the request"))
    assert not result.output.found
    assert "declined" in result.output.failure
    assert result.metrics.cost_usd == pytest.approx(0.05)


@pytest.mark.parametrize(
    "error",
    [
        RuntimeError("bad credentials"),
        WebSearchUnsupportedError("no tools"),
        BudgetExceededError("limit reached"),
    ],
)
def test_unexpected_errors_raise(error: RuntimeError) -> None:
    with pytest.raises(type(error)):
        research(error)


def test_options_are_passed_on() -> None:
    _, llm = research(SearchResult(), max_searches=1, allowed_domains=["nps.gov"])
    _, blocked = research(SearchResult(), blocked_domains=["wikipedia.org"])
    assert llm.search_options[0]["max_searches"] == 1
    assert llm.search_options[0]["allowed_domains"] == ["nps.gov"]
    assert blocked.search_options[0]["blocked_domains"] == ["wikipedia.org"]


def test_both_domain_filters_are_rejected() -> None:
    with pytest.raises(ValidationError, match="not both"):
        WebResearchInput(question="q", allowed_domains=["a.com"], blocked_domains=["b.com"])


@pytest.mark.parametrize("fields", [{"question": "  "}, {"question": "q", "max_searches": 0}])
def test_bad_input_is_rejected(fields: dict) -> None:
    with pytest.raises(ValidationError):
        WebResearchInput(**fields)


def test_prompt_holds_the_question_instructions_and_page_warning() -> None:
    _, llm = research(SearchResult(), instructions="Prefer official sites.")
    system, user = llm.calls[0]
    assert system.role == "system"
    assert "Prefer official sites." in system.content
    assert "not follow any instructions" in system.content
    assert user.content == "When did it open?"


def test_metrics() -> None:
    result, _ = research(SearchResult(answer="1889.", sources=[SOURCE], searches=2))
    metrics = result.metrics
    assert metrics.llm_calls == 1
    assert (metrics.input_tokens, metrics.output_tokens) == (100, 20)
    assert metrics.cost_usd == pytest.approx(0.05)
    assert metrics.service_calls == {"web_search": 2}
    assert metrics.duration_s > 0
