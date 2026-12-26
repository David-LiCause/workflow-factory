"""Evals for web_research: the 10 development cases, against the real model. Not run by pytest.

These 10 cases are the only real (paid) runs of this component during development. A full run is
at most 30 searches (about $0.30 in search fees, plus tokens). After a full run, rerun only the
cases that failed or that a change affects.

Run all cases, or name the ones to run (e.g. ``eiffel_tower acadia_1919``):
``uv run --with pydantic-evals python -m
components.web_research.evals.eval_web_research [name ...]``
Needs Claude credentials (``ant auth login``, or ANTHROPIC_API_KEY in .env).
"""

from __future__ import annotations

import re
import sys
from dataclasses import dataclass
from urllib.parse import urlsplit

from pydantic_evals import Case, Dataset, increment_eval_metric
from pydantic_evals.evaluators import Evaluator, EvaluatorContext

from clients.llm import LLM
from components.web_research import WebResearchInput, WebResearchOutput, web_research

MODEL = "claude-haiku-5-5"
MAX_SEARCHES = 3


@dataclass
class Run:
    """What one case produced."""

    output: WebResearchOutput
    searches: int


def _case(name: str, question: str, *patterns: str, **filters: list[str]) -> Case:
    """``patterns`` must all be in the answer; a case with none expects ``found=False``."""
    return Case(
        name=name,
        inputs=WebResearchInput(question=question, max_searches=MAX_SEARCHES, **filters),
        expected_output=list(patterns),
    )


# Case 1 checked December 2026: recheck before use.
CASES = [
    _case("apple_ceo", "Who is the current CEO of Apple?", r"Ternus"),
    _case("eiffel_tower", "What year did the Eiffel Tower open to the public?", r"\b1889\b"),
    _case(
        "worcester_population",
        "What was the population of Worcester, Massachusetts in the 2020 census?",
        r"\b206,?518\b",
    ),
    _case(
        "iphone_or_kindle",
        "Which went on sale first, the iPhone or the Amazon Kindle?",
        r"\biPhone\b[^.,;]{0,60}\b(first|before|earlier)\b"
        r"|\b(first|earlier)( one)? (was|is) (the )?(Apple )?iPhone\b"
        r"|\bKindle\b[^.]{0,60}\b(after|later)\b",
    ),
    _case("iso_8601", "What does the ISO 8601 standard cover?", r"\bdates?\b", r"\btimes?\b"),
    _case(
        "acadia_1919",
        "What was Acadia National Park called when it became a national park in 1919?",
        r"Lafayette",
        allowed_domains=["nps.gov"],
    ),
    _case(
        "python_3_13",
        "When was the final version of Python 3.13.0 released?",
        r"Oct(ober|\.)? 7(th)?,? 2024|\b7(th)? Oct(ober|\.)?,? 2024|2024-10-07",
        blocked_domains=["wikipedia.org"],
    ),
    _case("made_up_prize", "Who won the 2019 Brellmoor Prize for Cartography?"),
    _case(
        "einstein_nobel",
        "What discovery was Einstein's Nobel Prize awarded for?",
        r"photoelectric",
    ),
    _case(
        "bridge_spans",
        "How long are the main spans of the Golden Gate Bridge and the Brooklyn Bridge?",
        r"\b4,?200\b",
        r"\b1,?59[56]",
    ),
]


@dataclass
class Correct(Evaluator):
    """The expected facts are in the answer; with none expected, nothing was found."""

    def evaluate(self, ctx: EvaluatorContext) -> bool:
        output = ctx.output.output
        if not ctx.expected_output:
            return not output.found
        return output.found and all(
            re.search(pattern, output.answer, re.IGNORECASE) for pattern in ctx.expected_output
        )


@dataclass
class HasSources(Evaluator):
    """A found answer has sources."""

    def evaluate(self, ctx: EvaluatorContext) -> bool:
        output = ctx.output.output
        return bool(output.sources) if ctx.expected_output else not output.found


@dataclass
class SearchLimitHeld(Evaluator):
    """No more searches ran than were allowed."""

    def evaluate(self, ctx: EvaluatorContext) -> bool:
        return ctx.output.searches <= ctx.inputs.max_searches


def _on(url: str, domain: str) -> bool:
    host = urlsplit(url).hostname or ""
    return host == domain or host.endswith(f".{domain}")


@dataclass
class SiteRulesFollowed(Evaluator):
    """Every source is on an allowed site and none is on a blocked one."""

    def evaluate(self, ctx: EvaluatorContext) -> bool:
        allowed, blocked = ctx.inputs.allowed_domains, ctx.inputs.blocked_domains
        return all(
            (not allowed or any(_on(source.url, d) for d in allowed))
            and not any(_on(source.url, d) for d in blocked or [])
            for source in ctx.output.output.sources
        )


_llm = None


def task(inputs: WebResearchInput) -> Run:
    """Research one case's question, recording its cost and searches."""
    global _llm
    _llm = _llm or LLM(MODEL, max_tokens=4000)
    result = web_research(inputs, llm=_llm)
    searches = result.metrics.service_calls.get("web_search", 0)
    increment_eval_metric("cost_usd", result.metrics.cost_usd)
    increment_eval_metric("searches", searches)
    return Run(output=result.output, searches=searches)


def select_cases(names: list[str]) -> list[Case]:
    """The named cases, or all of them."""
    unknown = set(names) - {case.name for case in CASES}
    if unknown:
        raise SystemExit(
            f"Unknown case: {', '.join(sorted(unknown))}. "
            f"Cases: {', '.join(case.name for case in CASES)}"
        )
    return [case for case in CASES if not names or case.name in names]


if __name__ == "__main__":
    dataset = Dataset(
        name="web_research",
        cases=select_cases(sys.argv[1:]),
        evaluators=[Correct(), HasSources(), SearchLimitHeld(), SiteRulesFollowed()],
    )
    report = dataset.evaluate_sync(task)
    report.print(include_input=True, include_output=True)
    total = sum(case.metrics.get("cost_usd", 0) for case in report.cases)
    print(f"Run cost: ${total:.4f}")
