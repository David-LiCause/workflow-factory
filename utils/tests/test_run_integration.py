"""Tests for utils/run_integration.py: the command, the costs, and what a run saves."""

from pathlib import Path

import pytest

from clients.database import Database
from utils import run_integration
from utils.metrics import store

JUNIT = """<testsuites><testsuite tests="3" failures="{failed}" errors="0" skipped="0">
<testcase><properties><property name="cost_usd, easy" value="0"/></properties></testcase>
<testcase><properties><property name="cost_usd, hard" value="0.01"/></properties></testcase>
<testcase><properties><property name="cost_usd, hard" value="0.03"/>
<property name="other" value="x"/></properties></testcase>
</testsuite></testsuites>"""


@pytest.fixture
def db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Database:
    monkeypatch.setenv(store.WRITE_URL_VAR, f"sqlite:///{tmp_path / 'metrics.db'}")
    return store.open_store()


def test_command_runs_only_that_folder(tmp_path: Path) -> None:
    report = tmp_path / "r.xml"
    assert run_integration.command(tmp_path / "clients/store", report)[1:] == [
        *("-m", "pytest", "-v", "-m", "integration", f"--junitxml={report}"),
        str(tmp_path / "clients/store/tests/integration"),
    ]


def test_saves_counts_and_costs_by_label(db: Database, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(run_integration, "run_tests", lambda path: JUNIT.format(failed=0))
    assert run_integration.main("web_scraper") == 0
    (run,) = db.read("runs", store.Run)
    assert (run.type, run.target, run.status) == (
        "integration_tests",
        "components/web_scraper",
        "passed",
    )
    assert run.cost_usd == pytest.approx(0.04)
    (tests,) = db.read("test_results", store.TestResults)
    assert (tests.passed, tests.failed) == (3, 0)
    saved = {m.metric: m.value for m in db.read("measurements", store.Measurement)}
    assert saved == {"cost_usd, easy": 0, "cost_usd, hard": pytest.approx(0.02)}


def test_failed_tests_are_saved_too(db: Database, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(run_integration, "run_tests", lambda path: JUNIT.format(failed=1))
    assert run_integration.main("web_scraper") == 1
    assert [r.status for r in db.read("runs", store.Run)] == ["failed"]
    assert [t.failed for t in db.read("test_results", store.TestResults)] == [1]


def test_only_disabled_tests_is_not_a_pass(db: Database, monkeypatch: pytest.MonkeyPatch) -> None:
    junit = '<testsuites><testsuite tests="1" failures="0" errors="0" skipped="1"/></testsuites>'
    monkeypatch.setattr(run_integration, "run_tests", lambda path: junit)
    assert run_integration.main("web_scraper") == 2
    assert db.read("test_results", store.TestResults) == []


def test_tests_that_cannot_run_save_no_results(
    db: Database, monkeypatch: pytest.MonkeyPatch
) -> None:
    def fail(path: Path) -> str:
        raise run_integration.CouldNotRun

    monkeypatch.setattr(run_integration, "run_tests", fail)
    assert run_integration.main("web_scraper") == 2
    assert [r.status for r in db.read("runs", store.Run)] == ["failed"]
    assert db.read("test_results", store.TestResults) == []
