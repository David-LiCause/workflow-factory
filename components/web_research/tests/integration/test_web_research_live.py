"""Integration test for web_research: one real search (paid), eval case 2.

It checks the contract, not output quality.
Run, from the component folder: ``uv run pytest -m integration tests/integration``
Needs Claude credentials (``ant auth login``, or ANTHROPIC_API_KEY in .env).
"""

from __future__ import annotations

import pytest

from clients.llm import LLM
from components.web_research import WebResearchInput, web_research

pytestmark = pytest.mark.integration


def test_answers_with_sources(require_anthropic_credentials: None, record_property) -> None:
    question = WebResearchInput(
        question="What year did the Eiffel Tower open to the public?", max_searches=1
    )
    result = web_research(question, llm=LLM())
    record_property("cost_usd", result.metrics.cost_usd)
    assert result.output.found, result.output.failure
    assert result.output.answer
    assert result.output.sources[0].url.startswith("http")
    assert result.metrics.service_calls == {"web_search": 1}
    assert result.metrics.cost_usd > 0
