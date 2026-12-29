"""Tests for evals/run_evals.py: summarizing an eval report."""

from types import SimpleNamespace

from evals import run_evals


def case(score: float, passed: bool, **metrics: float) -> SimpleNamespace:
    return SimpleNamespace(
        scores={"Recall": SimpleNamespace(value=score)},
        assertions={"Correct": SimpleNamespace(value=passed)},
        metrics=metrics,
    )


def test_summary_averages_scores_and_totals_cost() -> None:
    cases = [case(1.0, True, cost_usd=0.01), case(0.5, False, cost_usd=0.02)]
    text = run_evals.summary(SimpleNamespace(cases=cases, failures=[]))
    assert text.splitlines() == ["Cases: 2", "Recall: 75%", "Correct: 50%", "Cost: $0.0300"]


def test_summary_reports_crashed_cases_and_missing_cost() -> None:
    text = run_evals.summary(SimpleNamespace(cases=[case(1.0, True)], failures=[object()]))
    assert "Cases: 2 (1 crashed)" in text
    assert "Cost: not reported" in text
    assert "leave out the crashed cases" in text
