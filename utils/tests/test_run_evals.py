"""Tests for utils/run_evals.py: averaging eval reports, and what a run saves."""

import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from utils import run_evals
from utils.metrics import store


def case(score: float, passed: bool, **metrics: float) -> SimpleNamespace:
    return SimpleNamespace(
        scores={"Recall": SimpleNamespace(value=score)},
        assertions={"Correct": SimpleNamespace(value=passed)},
        metrics=metrics,
        task_duration=2.0,
        evaluator_failures=[],
    )


def report(*cases: SimpleNamespace, failures: int = 0) -> SimpleNamespace:
    return SimpleNamespace(cases=list(cases), failures=[object()] * failures)


def test_averages_per_case_and_totals_cost() -> None:
    cases = [case(1.0, True, cost_usd=0.01), case(0.5, False, cost_usd=0.02)]
    values, cost = run_evals.measure([report(*cases)])
    assert values == {
        "Recall": 0.75,
        "Correct": 0.5,
        "duration_s": 2.0,
        "cost_usd": pytest.approx(0.015),
        "cases": 2,
        "crashed_cases": 0,
    }
    assert cost == pytest.approx(0.03)
    assert "Correct: 50%\nTime per case: 2.0 s\nCost: $0.0300" in run_evals.summary(values, cost)


def test_crashed_cases_and_evaluators_are_counted() -> None:
    broken = case(1.0, True)
    broken.evaluator_failures = [object()]
    values, cost = run_evals.measure([report(broken, failures=1)])
    assert (values["cases"], values["crashed_cases"], cost) == (2, 2, None)
    text = run_evals.summary(values, cost)
    assert "Cases: 2 (2 crashed)" in text
    assert "Cost: not reported" in text


@pytest.mark.parametrize(("failures", "code", "status"), [(0, 0, "passed"), (1, 1, "failed")])
def test_saves_scores_with_their_targets(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, failures: int, code: int, status: str
) -> None:
    monkeypatch.setenv(store.WRITE_URL_VAR, f"sqlite:///{tmp_path / 'metrics.db'}")
    db = store.open_store()
    result = report(case(1.0, True, cost_usd=0.01), failures=failures)

    def run_path(*args: object, **kwargs: object) -> dict[str, object]:
        assert sys.argv == ["run_evals.py"]  # an eval script reads arguments as case names
        return {"report": result}

    monkeypatch.setattr(sys, "argv", ["run_evals.py", "web_research"])
    monkeypatch.setattr(run_evals.runpy, "run_path", run_path)
    assert run_evals.main("web_research") == code
    (run,) = db.read("runs", store.Run)
    assert (run.type, run.target, run.status, run.cost_usd) == (
        "evals",
        "components/web_research",
        status,
        0.01,
    )
    saved = {m.metric: (m.value, m.target) for m in db.read("measurements", store.Measurement)}
    assert saved["Correct"] == (1.0, 0.9)  # the README's target
    assert saved["Recall"] == (1.0, None)
