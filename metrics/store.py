"""Save runs and their results to the metrics database.

The tables are defined twice: here, for local SQLite files, and in ``supabase/migrations/``, for
Supabase. Change both together (``tests/test_metrics_store.py`` checks that they match).
"""

from __future__ import annotations

import os
import subprocess
import time
import uuid
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

from pydantic import BaseModel

from clients.database import Database

ROOT = Path(__file__).resolve().parents[1]
WRITE_URL_VAR = "METRICS_WRITE_DATABASE_URL"
LOCAL_URL = f"sqlite:///{ROOT / 'data/db/metrics/metrics.db'}"


class Run(BaseModel):
    """One test, eval or workflow run."""

    id: str
    type: str  # "unit_tests" for now
    target: str  # what ran, e.g. "all"
    branch: str
    commit_sha: str
    status: Literal["running", "passed", "failed"]
    started_at: datetime
    duration_seconds: float | None = None  # None while running
    cost_usd: float | None = None
    actions_url: str | None = None  # None outside GitHub Actions


class Coverage(BaseModel):
    """How much of one client, component or workflow its unit tests ran."""

    run_id: str
    kind: Literal["client", "component", "workflow"]
    name: str  # folder name, e.g. "web_scraper"
    lines_covered: int
    lines_total: int
    percent: float


class TestResults(BaseModel):
    """How many unit tests of one client, component or workflow passed and failed."""

    __test__ = False  # not a test class

    run_id: str
    kind: Literal["client", "component", "workflow"]
    name: str
    passed: int
    failed: int  # includes tests that crashed


def open_store() -> Database:
    """The metrics database: ``METRICS_WRITE_DATABASE_URL`` if set, else a local SQLite file."""
    db = Database(os.environ.get(WRITE_URL_VAR) or LOCAL_URL)
    db.ensure_table("runs", Run, key="id")
    db.ensure_table("coverage", Coverage, key=("run_id", "kind", "name"))
    db.ensure_table("test_results", TestResults, key=("run_id", "kind", "name"))
    return db


@contextmanager
def record_run(db: Database, type: str, target: str) -> Iterator[Run]:
    """Save a run as "running", then as "passed" when the block ends, or "failed" if it raises."""
    run = Run(
        id=uuid.uuid4().hex,
        type=type,
        target=target,
        status="running",
        started_at=datetime.now(UTC),
        **source(os.environ),
    )
    db.upsert("runs", [run])
    start = time.monotonic()
    run.status = "failed"  # unless the block finishes
    try:
        yield run
        run.status = "passed"
    finally:
        run.duration_seconds = round(time.monotonic() - start, 2)
        db.upsert("runs", [run])


def source(env: Mapping[str, str]) -> dict[str, str | None]:
    """The branch, commit and Actions link of this run: from GitHub Actions, else from git."""
    if env.get("GITHUB_ACTIONS") == "true":
        url = f"{env['GITHUB_SERVER_URL']}/{env['GITHUB_REPOSITORY']}"
        return {
            "branch": env["GITHUB_REF_NAME"],
            "commit_sha": env["GITHUB_SHA"],
            "actions_url": f"{url}/actions/runs/{env['GITHUB_RUN_ID']}",
        }
    return {
        "branch": _git("rev-parse", "--abbrev-ref", "HEAD"),
        "commit_sha": _git("rev-parse", "HEAD"),
        "actions_url": None,
    }


def _git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, capture_output=True, text=True, check=True
    ).stdout.strip()
