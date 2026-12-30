"""Integration test for text_to_structured_data: one call to Claude, on the cheapest model.

Run, from the workspace root: `make integration-test name=text_to_structured_data`
Needs OPENROUTER_API_KEY in .env; fails without it.
"""

from __future__ import annotations

import pytest
from pydantic import BaseModel, Field

from clients.llm import LLM
from components.text_to_structured_data import (
    TextToStructuredDataInput,
    text_to_structured_data,
)

pytestmark = pytest.mark.integration

MODEL = "anthropic/claude-haiku-5.5"  # cheapest current model

TABLE = """\
| Company | HQ |
| --- | --- |
| Acme Health | Boston |
| Beta Care | Austin |
| Gamma Labs | Denver |
"""


class Company(BaseModel):
    name: str = Field(description="Company name as written in the text.")


def test_returns_exactly_the_three_companies(require_openrouter_key, record_property):
    result = text_to_structured_data(
        TextToStructuredDataInput(text=TABLE), row_model=Company, llm=LLM(MODEL, max_tokens=4000)
    )
    record_property("cost_usd", result.metrics.cost_usd)

    names = [r.row.name for r in result.output.rows]
    assert names == ["Acme Health", "Beta Care", "Gamma Labs"]
