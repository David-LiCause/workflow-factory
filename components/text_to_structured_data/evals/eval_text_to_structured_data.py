"""Evals for text_to_structured_data: 21 real articles with known answers, against the real model.
Not run by pytest.

The articles and answers are in ``articles.py``, and the matching rules in ``scoring.py``.
Run all of them, or name the ones to run (e.g. ``deal_disney award_epscor``):
``uv run --with pydantic-evals python -m
components.text_to_structured_data.evals.eval_text_to_structured_data [name ...]``
Needs Claude credentials (``ant auth login``, or ANTHROPIC_API_KEY in .env).
"""

from __future__ import annotations

import sys
from dataclasses import dataclass

from pydantic import BaseModel
from pydantic_evals import Case, Dataset, increment_eval_metric
from pydantic_evals.evaluators import Evaluator, EvaluatorContext

from clients.llm import LLM
from components.text_to_structured_data import (
    TextToStructuredDataInput,
    text_to_structured_data,
)
from components.text_to_structured_data.evals.articles import (
    ARTICLES,
    INSTRUCTIONS,
    MATCH_ON,
    Article,
)
from components.text_to_structured_data.evals.scoring import (
    details_correct,
    no_extra_rows,
    rows_found,
)

MODEL = "claude-haiku-5-5"


def _rows(ctx: EvaluatorContext) -> tuple:
    """The expected rows, the returned rows and the field to match them on."""
    return ctx.expected_output, ctx.output, MATCH_ON[ctx.inputs.row_model]


@dataclass
class RowsFound(Evaluator):
    """Share of the article's rows that were found. Not scored if the article has none."""

    def evaluate(self, ctx: EvaluatorContext) -> dict[str, float]:
        score = rows_found(*_rows(ctx))
        return {} if score is None else {"RowsFound": score}


@dataclass
class NoExtraRows(Evaluator):
    """Share of the returned rows that are really in the article."""

    def evaluate(self, ctx: EvaluatorContext) -> float:
        return no_extra_rows(*_rows(ctx))


@dataclass
class DetailsCorrect(Evaluator):
    """Share of details that are right in the rows found. Not scored if none were found."""

    def evaluate(self, ctx: EvaluatorContext) -> dict[str, float]:
        score = details_correct(*_rows(ctx))
        return {} if score is None else {"DetailsCorrect": score}


_llm = None


def task(article: Article) -> list[BaseModel]:
    """Extract one article's rows, recording the cost. Rejected rows count as not returned."""
    global _llm
    _llm = _llm or LLM(MODEL, max_tokens=8000)
    result = text_to_structured_data(
        TextToStructuredDataInput(text=article.text, instructions=INSTRUCTIONS[article.row_model]),
        row_model=article.row_model,
        llm=_llm,
    )
    increment_eval_metric("cost_usd", result.metrics.cost_usd)
    return [r.row for r in result.output.rows]


def select_cases(names: list[str]) -> list[Case]:
    """The named articles, or all of them."""
    unknown = set(names) - {article.name for article in ARTICLES}
    if unknown:
        raise SystemExit(
            f"Unknown case: {', '.join(sorted(unknown))}. "
            f"Cases: {', '.join(article.name for article in ARTICLES)}"
        )
    return [
        Case(name=article.name, inputs=article, expected_output=article.rows)
        for article in ARTICLES
        if not names or article.name in names
    ]


if __name__ == "__main__":
    dataset = Dataset(
        name="text_to_structured_data",
        cases=select_cases(sys.argv[1:]),
        evaluators=[RowsFound(), NoExtraRows(), DetailsCorrect()],
    )
    report = dataset.evaluate_sync(task)
    report.print(include_output=True, include_expected_output=True)
