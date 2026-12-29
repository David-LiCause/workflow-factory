"""Evals for the digest: run the graph on 30 real arXiv papers and score what it records.

``cases/real_papers.xml`` holds the papers as arXiv returned them on 2026-12-29, cut down to the
fields the workflow reads (arXiv metadata is CC0). ``cases/real_papers.json`` holds the known
answers, written by reading each abstract against the field descriptions in ``models.py``, not by
running the workflow. Each paper's source is ``https://arxiv.org/abs/<arxiv_id>``. An answer lists
only the fields its abstract settles; ``why`` gives the reason, and ``borderline`` marks papers a
careful reader could label the other way.

The feed is saved as the run date's feed, so nothing is fetched; the real model extracts. All the
papers are one case, so the scores are shares of papers and the time and cost are for one run.
Run: `make evals name=health-ai-research-digest`
Needs Claude credentials (`ant auth login`, or ANTHROPIC_API_KEY in .env).
"""

from __future__ import annotations

import json
import tempfile
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

from pydantic import BaseModel
from pydantic_evals import Case, Dataset, increment_eval_metric
from pydantic_evals.evaluators import Evaluator, EvaluatorContext

from health_ai_research_digest.context import Context
from health_ai_research_digest.digest.graph import graph
from health_ai_research_digest.models import PAPERS_TABLE, PaperRow

CASES_DIR = Path(__file__).with_name("cases")

Papers = dict[str, dict[str, Any]]  # arxiv_id -> its fields


class EvalInput(BaseModel):
    feed: str  # file in cases/
    run_date: date


def load_answers(name: str) -> Papers:
    answers = json.loads((CASES_DIR / name).read_text(encoding="utf-8"))
    return {answer["arxiv_id"]: answer for answer in answers}


def field_checks(output: Papers, expected: Papers) -> dict[str, bool]:
    """Whether each known field is right, for the papers that have a row.

    ``clinical_area`` must be one of the accepted names, ``data_modality`` must match, and
    ``datasets`` must name every dataset listed.
    """
    checks = {}
    for arxiv_id, answer in expected.items():
        if arxiv_id not in output:
            continue
        found = {k: str(v).strip().lower() for k, v in output[arxiv_id].items()}
        if areas := answer.get("clinical_area"):
            checks[f"{arxiv_id} clinical_area"] = found["clinical_area"] in areas
        if modality := answer.get("data_modality"):
            checks[f"{arxiv_id} data_modality"] = found["data_modality"] == modality
        if names := answer.get("datasets"):
            checks[f"{arxiv_id} datasets"] = all(n.lower() in found["datasets"] for n in names)
    return checks


def health_checks(output: Papers, expected: Papers) -> dict[str, bool]:
    """Whether each paper is classified correctly. A paper without a row counts as wrong."""
    return {
        f"{arxiv_id} is_health_ai": output.get(arxiv_id, {}).get("is_health_ai")
        == answer["is_health_ai"]
        for arxiv_id, answer in expected.items()
    }


def share(checks: dict[str, bool]) -> float:
    return sum(checks.values()) / len(checks) if checks else 0.0


@dataclass
class EveryPaperHasARow(Evaluator):
    """Share of the feed's papers written to ``papers`` (the rest went to the review queue)."""

    def evaluate(self, ctx: EvaluatorContext) -> float:
        return len(set(ctx.output) & set(ctx.expected_output)) / len(ctx.expected_output)


@dataclass
class HealthAICorrect(Evaluator):
    """Share of papers classified correctly as health AI or not."""

    def evaluate(self, ctx: EvaluatorContext) -> float:
        return share(health_checks(ctx.output, ctx.expected_output))


@dataclass
class FieldsCorrect(Evaluator):
    """Share of the other known fields that are right."""

    def evaluate(self, ctx: EvaluatorContext) -> float:
        return share(field_checks(ctx.output, ctx.expected_output))


dataset = Dataset(
    name="digest",
    cases=[
        Case(
            name="real_papers",
            inputs=EvalInput(feed="real_papers.xml", run_date=date(2026, 12, 29)),
            expected_output=load_answers("real_papers.json"),
        )
    ],
    evaluators=[EveryPaperHasARow(), HealthAICorrect(), FieldsCorrect()],
)


def task(inputs: EvalInput) -> Papers:
    """Run the digest on one saved feed in a temp folder; return the papers written, by ID."""
    with tempfile.TemporaryDirectory() as tmp:
        context = Context(
            storage_root=f"{tmp}/storage",
            database_url=f"sqlite:///{tmp}/eval.db",
            run_date=inputs.run_date,
        )
        feed = (CASES_DIR / inputs.feed).read_text(encoding="utf-8")
        context.storage.write_text(f"feeds/arxiv_{inputs.run_date}.xml", feed)
        state = graph.invoke({}, context=context)
        metrics = state.get("metrics", [])
        increment_eval_metric("cost_usd", sum(m.cost_usd for m in metrics))
        increment_eval_metric("errors", len(state.get("errors", [])))
        rows = context.db.read(PAPERS_TABLE, PaperRow)
        return {r.arxiv_id: r.model_dump(mode="json") for r in rows}


def print_mistakes(output: Papers, expected: Papers) -> None:
    """Each wrong answer, next to what was expected."""
    checks = {**health_checks(output, expected), **field_checks(output, expected)}
    for name, right in checks.items():
        if not right:
            arxiv_id, field = name.split()
            found = output.get(arxiv_id, {}).get(field, "no row")
            print(f"Wrong: {name}: got {found!r}, expected {expected[arxiv_id][field]!r}")


if __name__ == "__main__":
    report = dataset.evaluate_sync(task)
    report.print()
    for case in report.cases:
        print_mistakes(case.output, case.expected_output)
