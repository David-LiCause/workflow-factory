"""Tests for utils/run_coverage.py: reading the reports, and what a run saves."""

from pathlib import Path

import pytest

from clients.database import Database
from utils import run_coverage
from utils.metrics import store
from utils.run_coverage import CouldNotRun, Measured

JUNIT = (
    '<testsuites><testsuite tests="10" failures="2" errors="1" skipped="3"></testsuite>'
    "</testsuites>"
)


def coverage_json(covered: int, total: int) -> dict:
    return {"totals": {"covered_lines": covered, "num_statements": total}}


@pytest.fixture
def db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Database:
    monkeypatch.setenv(store.WRITE_URL_VAR, f"sqlite:///{tmp_path / 'metrics.db'}")
    return store.open_store()


def fake_measure(monkeypatch: pytest.MonkeyPatch, failed: int) -> None:
    monkeypatch.setattr(run_coverage, "measure", lambda folder: Measured(folder, 8, failed, 9, 10))


def test_parse_counts_crashed_as_failed_and_leaves_out_skipped() -> None:
    measured = run_coverage.parse("clients/llm", coverage_json(9, 20), JUNIT)
    assert measured == Measured("clients/llm", passed=4, failed=3, lines_covered=9, lines_total=20)


def test_no_measured_code_is_an_error() -> None:
    with pytest.raises(ValueError, match="clients/llm"):
        run_coverage.parse("clients/llm", coverage_json(0, 0), JUNIT)


def test_one_folder(db: Database, monkeypatch: pytest.MonkeyPatch) -> None:
    fake_measure(monkeypatch, failed=0)
    assert run_coverage.main("web_research") == 0
    (run,) = db.read("runs", store.Run)
    assert (run.status, run.target) == ("passed", "components/web_research")
    (tests,) = db.read("test_results", store.TestResults)
    assert (tests.kind, tests.name, tests.passed) == ("component", "web_research", 8)
    (coverage,) = db.read("coverage", store.Coverage)
    assert coverage.percent == 90.0


def test_workflow_runs_what_it_uses_too(db: Database, monkeypatch: pytest.MonkeyPatch) -> None:
    fake_measure(monkeypatch, failed=0)
    monkeypatch.setattr(run_coverage, "used_by", lambda root, folder: ["clients/llm"])
    assert run_coverage.main("irl-events-digest") == 0
    (run,) = db.read("runs", store.Run)
    assert run.target == "workflows/irl-events-digest"
    saved = {(t.kind, t.name) for t in db.read("test_results", store.TestResults)}
    assert saved == {("workflow", "irl-events-digest"), ("client", "llm")}


def test_every_folder(db: Database, monkeypatch: pytest.MonkeyPatch) -> None:
    fake_measure(monkeypatch, failed=0)
    assert run_coverage.main() == 0
    assert len(db.read("coverage", store.Coverage)) == len(run_coverage.targets())


def test_failed_tests_are_saved_too(db: Database, monkeypatch: pytest.MonkeyPatch) -> None:
    fake_measure(monkeypatch, failed=2)
    assert run_coverage.main("llm") == 1
    assert [r.status for r in db.read("runs", store.Run)] == ["failed"]
    assert [t.failed for t in db.read("test_results", store.TestResults)] == [2]
    assert len(db.read("coverage", store.Coverage)) == 1


def test_tests_that_cannot_run_save_no_results(
    db: Database, monkeypatch: pytest.MonkeyPatch
) -> None:
    def fail(folder: str) -> Measured:
        raise CouldNotRun(folder)

    monkeypatch.setattr(run_coverage, "measure", fail)
    assert run_coverage.main("llm") == 2
    assert [r.status for r in db.read("runs", store.Run)] == ["failed"]
    assert db.read("test_results", store.TestResults) == []
