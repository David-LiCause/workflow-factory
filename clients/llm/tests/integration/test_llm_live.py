"""Integration tests for LLM.

Talks to the Claude, OpenAI and Gemini APIs (cheap models): for
each, 2 short calls and 1 web search.
Checks structure, not exact wording.
Run, from the client folder: `uv run pytest -m integration tests/integration`
Needs Claude credentials: `ant auth login` (local), or ANTHROPIC_API_KEY in .env (unattended runs).
The `require_anthropic_credentials` fixture fails the test if neither is available.
The OpenAI and Gemini tests are disabled for now (see the README).
The OpenAI tests need OPENAI_API_KEY and fail without it. Run only them with `-k openai`.
The Gemini tests need GEMINI_API_KEY and fail without it. Run only them with `-k gemini`.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from pydantic import BaseModel

from clients.llm import LLM, Message, Usage

pytestmark = pytest.mark.integration

MODEL = "claude-haiku-5-5"  # cheapest current model


class Capital(BaseModel):
    country: str
    capital: str


@pytest.fixture
def llm(require_anthropic_credentials) -> LLM:
    return LLM(MODEL, max_tokens=4000)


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


# To turn them back on: remove these, and the README's "Disabled for now" line.
openai_disabled = pytest.mark.skip(reason="Disabled for now: no OpenAI key is set up")
gemini_disabled = pytest.mark.skip(reason="Disabled for now: no Gemini key is set up")


def test_complete_returns_text(llm, usage):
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


def test_complete_structured_returns_schema_instance(llm, usage):
    result = llm.complete_structured(
        [
            Message(
                role="user", content="What is the capital of Japan? Fill in country and capital."
            )
        ],
        Capital,
        usage=usage,
    )

    assert isinstance(result, Capital)
    assert result.country.lower() == "japan"
    assert result.capital.lower() == "tokyo"
    assert_counted(usage)


def test_search_runs_one_real_search_and_cites_it(llm, usage):
    result = llm.search(
        [
            Message(
                role="user",
                content="Search the web: in what year did the Eiffel Tower open? Cite your source.",
            )
        ],
        max_searches=1,
        usage=usage,
    )

    assert "1889" in result.answer
    assert result.searches == usage.searches == 1
    assert result.sources
    assert all(s.url.startswith("http") and s.quoted_text for s in result.sources)
    assert_counted(usage)


OPENAI_MODEL = "openai:gpt-6-luna"  # cheapest current model


@pytest.fixture
def openai_llm(require_env) -> LLM:
    require_env("OPENAI_API_KEY")
    return LLM(OPENAI_MODEL, max_tokens=4000)


@openai_disabled
def test_openai_complete_returns_text(openai_llm, usage):
    test_complete_returns_text(openai_llm, usage)


@openai_disabled
def test_openai_complete_structured_returns_schema_instance(openai_llm, usage):
    test_complete_structured_returns_schema_instance(openai_llm, usage)


@openai_disabled
def test_openai_search_runs_one_real_search_and_cites_it(openai_llm, usage):
    result = openai_llm.search(
        [
            Message(
                role="user",
                content="Search the web: in what year did the Eiffel Tower open? Cite your source.",
            )
        ],
        max_searches=1,
        usage=usage,
    )

    assert "1889" in result.answer
    assert result.searches == usage.searches == 1
    assert result.sources
    assert all(s.url.startswith("http") for s in result.sources)
    assert_counted(usage)


GEMINI_MODEL = "gemini:gemini-3.1-flash-lite"  # cheapest current model


@pytest.fixture
def gemini_llm(require_env) -> LLM:
    require_env("GEMINI_API_KEY")
    return LLM(GEMINI_MODEL, max_tokens=4000)


@gemini_disabled
def test_gemini_complete_returns_text(gemini_llm, usage):
    test_complete_returns_text(gemini_llm, usage)


@gemini_disabled
def test_gemini_complete_structured_returns_schema_instance(gemini_llm, usage):
    test_complete_structured_returns_schema_instance(gemini_llm, usage)


@gemini_disabled
def test_gemini_search_runs_a_real_search_and_cites_it(gemini_llm, usage):
    result = gemini_llm.search(
        [
            Message(
                role="user",
                content="Search the web: in what year did the Eiffel Tower open? Cite your source.",
            )
        ],
        max_searches=1,
        usage=usage,
    )

    assert "1889" in result.answer
    assert result.searches == usage.searches >= 1  # the limit can't be enforced
    assert result.sources
    assert all(s.url.startswith("http") for s in result.sources)
    assert_counted(usage)
