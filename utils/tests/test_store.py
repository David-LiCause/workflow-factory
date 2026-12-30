"""Tests for utils/metrics/store.py: recording runs, and matching the Supabase migrations."""

import re
from pathlib import Path

import pytest

from clients.database import Database
from utils.folders import ROOT
from utils.metrics import store

MIGRATIONS = ROOT / "infrastructure/supabase/migrations"


@pytest.fixture
def db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Database:
    monkeypatch.setenv(store.WRITE_URL_VAR, f"sqlite:///{tmp_path / 'metrics.db'}")
    return store.open_store()


def test_run_is_running_then_passed(db: Database) -> None:
    with store.record_run(db, type="unit_tests", target="all"):
        (during,) = db.read("runs", store.Run)
        assert (during.status, during.duration_seconds) == ("running", None)
    (after,) = db.read("runs", store.Run)
    assert after.status == "passed"
    assert after.duration_seconds is not None


def test_run_that_raises_is_failed(db: Database) -> None:
    with pytest.raises(RuntimeError), store.record_run(db, type="unit_tests", target="all"):
        raise RuntimeError
    (run,) = db.read("runs", store.Run)
    assert run.status == "failed"
    assert run.duration_seconds is not None


def test_source_in_github_actions() -> None:
    env = {
        "GITHUB_ACTIONS": "true",
        "GITHUB_SERVER_URL": "https://github.com",
        "GITHUB_REPOSITORY": "o/r",
        "GITHUB_REF_NAME": "main",
        "GITHUB_SHA": "abc",
        "GITHUB_RUN_ID": "7",
    }
    assert store.source(env) == {
        "branch": "main",
        "commit_sha": "abc",
        "actions_url": "https://github.com/o/r/actions/runs/7",
    }


@pytest.mark.parametrize(
    ("table", "model"),
    [
        ("runs", store.Run),
        ("coverage", store.Coverage),
        ("test_results", store.TestResults),
        ("measurements", store.Measurement),
    ],
)
def test_model_matches_migration(table: str, model: type) -> None:
    sql = "\n".join(p.read_text() for p in sorted(MIGRATIONS.glob("*.sql")))
    body = re.search(rf"create table metrics\.{table} \((.*?)\n\);", sql, re.DOTALL).group(1)
    names = [line.split()[0] for line in body.splitlines() if line.strip()]
    assert [n for n in names if n != "primary"] == list(model.model_fields)
