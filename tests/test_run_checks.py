"""Tests for dev/run_checks.py: finding what to run, and summarizing an eval report."""

import importlib.util
from pathlib import Path
from types import SimpleNamespace

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "dev/run_checks.py"
spec = importlib.util.spec_from_file_location("run_checks", SCRIPT)
run_checks = importlib.util.module_from_spec(spec)
spec.loader.exec_module(run_checks)


@pytest.fixture
def root(tmp_path: Path) -> Path:
    for file in (
        "clients/store/tests/integration/test_store_live.py",
        "clients/files/tests/unit/test_files.py",
        "components/research/evals/eval_research.py",
        "components/store/evals/eval_store.py",
        "workflows/news-digest/evals/eval_digest.py",
    ):
        path = tmp_path / file
        path.parent.mkdir(parents=True)
        path.touch()
        (tmp_path / Path(*Path(file).parts[:2]) / "README.md").touch()
    return tmp_path


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("research", "components/research"),
        ("news-digest", "workflows/news-digest"),
        ("news_digest", "workflows/news-digest"),
        ("components/store", "components/store"),
        ("workflows/news-digest/", "workflows/news-digest"),
    ],
)
def test_finds_folder(root: Path, name: str, expected: str) -> None:
    assert run_checks.find(name, "evals", root) == root / expected


@pytest.mark.parametrize(
    ("name", "check", "message"),
    [
        ("", "evals", "make evals name=<name>"),
        ("nope", "evals", "is called 'nope'(.|\n)*components/research"),
        ("store", "evals", "name=clients/store or name=components/store"),
        ("files", "evals", "clients/files has no evals. Clients never do."),
        ("files", "integration-test", "clients/files has no integration tests."),
    ],
)
def test_nothing_to_run_exits_with_reason(root: Path, name: str, check: str, message: str) -> None:
    with pytest.raises(SystemExit, match=message):
        run_checks.find(name, check, root)


def case(score: float, passed: bool, **metrics: float) -> SimpleNamespace:
    return SimpleNamespace(
        scores={"Recall": SimpleNamespace(value=score)},
        assertions={"Correct": SimpleNamespace(value=passed)},
        metrics=metrics,
    )


def test_summary_averages_scores_and_totals_cost() -> None:
    cases = [case(1.0, True, cost_usd=0.01), case(0.5, False, cost_usd=0.02)]
    text = run_checks.summary(SimpleNamespace(cases=cases, failures=[]))
    assert text.splitlines() == ["Cases: 2", "Recall: 75%", "Correct: 50%", "Cost: $0.0300"]


def test_summary_reports_crashed_cases_and_missing_cost() -> None:
    text = run_checks.summary(SimpleNamespace(cases=[case(1.0, True)], failures=[object()]))
    assert "Cases: 2 (1 crashed)" in text
    assert "Cost: not reported" in text
    assert "leave out the crashed cases" in text


def test_integration_command_runs_only_that_folder(root: Path) -> None:
    command = run_checks.integration_command(root / "clients/store")
    assert command[1:] == [
        *("-m", "pytest", "-v", "-m", "integration"),
        str(root / "clients/store/tests/integration"),
    ]
