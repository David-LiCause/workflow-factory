"""Integration tests for LLM.

Calls a cheap Claude, OpenAI and Gemini model through OpenRouter: for each, 2 short calls and 1 web
search. Checks structure, not exact wording.
Run, from the workspace root: `uv run pytest -m integration clients/llm`
Needs OPENROUTER_API_KEY in .env; fails without it.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from pydantic import BaseModel

from clients.llm import LLM, Message, Usage

pytestmark = pytest.mark.integration

CLAUDE = "anthropic/claude-haiku-5.5"
MODELS = [CLAUDE, "openai/gpt-5.6-luna", "google/gemini-3.1-flash-lite"]


class Capital(BaseModel):
    country: str
    capital: str


@pytest.fixture(params=MODELS)
def llm(request: pytest.FixtureRequest, require_openrouter_key: None) -> LLM:
    return LLM(request.param, max_tokens=4000)


@pytest.fixture
def usage(record_property) -> Iterator[Usage]:
    """Counts a test's calls, and reports their cost to ``make integration-test``."""
    counted = Usage()
    yield counted
    record_property("cost_usd", counted.cost_usd)


def assert_counted(usage: Usage) -> None:
    assert usage.input_tokens > 0
    assert usage.output_tokens > 0
    assert usage.cost_usd > 0


def test_complete_returns_text(llm: LLM, usage: Usage) -> None:
    reply = llm.complete(
        [
            Message(role="system", content="Answer in one word."),
            Message(role="user", content="What is the capital of France?"),
        ],
        usage=usage,
    )

    assert reply.role == "assistant"
    assert "paris" in reply.content.lower()
    assert_counted(usage)


def test_complete_structured_returns_schema_instance(llm: LLM, usage: Usage) -> None:
    question = "What is the capital of Japan? Fill in country and capital."
    result = llm.complete_structured([Message(role="user", content=question)], Capital, usage=usage)

    assert isinstance(result, Capital)
    assert result.country.lower() == "japan"
    assert result.capital.lower() == "tokyo"
    assert_counted(usage)


def test_search_runs_one_real_search_and_gives_its_sources(llm: LLM, usage: Usage) -> None:
    question = "Search the web: in what year did the Eiffel Tower open? Link the page you used."
    result = llm.search([Message(role="user", content=question)], max_searches=1, usage=usage)

    assert "1889" in result.answer
    assert result.searches == usage.searches == 1
    assert result.sources
    assert all(s.url.startswith("http") for s in result.sources)
    if llm.model == CLAUDE:
        assert any(s.quoted_text for s in result.sources)
    assert_counted(usage)
