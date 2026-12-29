"""Evals for Collect: run the graph on 12 saved listing pages and score the events it saves.

The pages and their known answers are in ``pages.py``, and how a saved event is matched to a known
one is in ``scoring.py``. Each page is saved as that site's page for the day it was fetched, so
nothing is fetched; the real model extracts.
Run all pages, or name the ones to run (e.g. ``medcity_ipo fierce_payers_dec``):
`uv run --with pydantic-evals python workflows/healthtech-news-events/evals/eval_collect.py [name ...]`
Needs Claude credentials (`ant auth login`, or ANTHROPIC_API_KEY in .env).
"""  # noqa: E501

from __future__ import annotations

import dataclasses
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

from pydantic_evals import Case, Dataset, increment_eval_metric
from pydantic_evals.evaluators import Evaluator, EvaluatorContext

from healthtech_news_events.collect.graph import build_graph
from healthtech_news_events.collect.nodes import snapshot_path
from healthtech_news_events.collect.sources import SOURCES
from healthtech_news_events.context import Context
from healthtech_news_events.models import EVENTS_TABLE, Event

sys.path.insert(0, str(Path(__file__).parent))  # `make evals` doesn't add this folder
import scoring  # noqa: E402

from pages import PAGES, Page  # noqa: E402

CASES_DIR = Path(__file__).with_name("cases")


def _score(value: float | None) -> float | dict:
    """No score at all, rather than 0, when there is nothing to measure."""
    return {} if value is None else value


@dataclass
class EventsFound(Evaluator):
    """Share of the page's events found."""

    def evaluate(self, ctx: EvaluatorContext) -> float | dict:
        return _score(scoring.events_found(ctx.output, ctx.expected_output))


@dataclass
class NoExtraEvents(Evaluator):
    """Share of the saved events that are real ones."""

    def evaluate(self, ctx: EvaluatorContext) -> float | dict:
        return _score(scoring.no_extra_events(ctx.output, ctx.expected_output))


@dataclass
class FieldsCorrect(Evaluator):
    """Share of the details that are right, on the events found."""

    def evaluate(self, ctx: EvaluatorContext) -> float | dict:
        return _score(scoring.fields_correct(ctx.output, ctx.expected_output))


def task(page: Page) -> list[Event]:
    """Run Collect on one saved page in a temp folder; return the events saved."""
    site = next(s for s in SOURCES if s.name == page.source)
    source = dataclasses.replace(site, pages=((page.name, page.url),))
    with tempfile.TemporaryDirectory() as tmp:
        context = Context(
            storage_root=f"{tmp}/storage",
            database_url=f"sqlite:///{tmp}/eval.db",
            run_date=page.fetched,
        )
        text = (CASES_DIR / f"{page.name}.md").read_text(encoding="utf-8")
        context.storage.write_text(snapshot_path(source, page.name, context), text)
        state = build_graph([source]).invoke({}, context=context)
        increment_eval_metric("cost_usd", sum(m.cost_usd for m in state.get("metrics", [])))
        increment_eval_metric("errors", len(state.get("errors", [])))
        return context.db.read(EVENTS_TABLE, Event)


def make_dataset(names: list[str]) -> Dataset:
    """The named pages, or all of them."""
    if unknown := set(names) - {page.name for page in PAGES}:
        raise SystemExit(
            f"Unknown page: {', '.join(sorted(unknown))}. "
            f"Pages: {', '.join(page.name for page in PAGES)}"
        )
    return Dataset(
        name="collect",
        cases=[
            Case(name=page.name, inputs=page, expected_output=page.events)
            for page in PAGES
            if not names or page.name in names
        ],
        evaluators=[EventsFound(), NoExtraEvents(), FieldsCorrect()],
    )


if __name__ == "__main__":
    report = make_dataset(sys.argv[1:]).evaluate_sync(task)
    report.print(include_output=True)
