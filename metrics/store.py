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
from metrics.readme import read_section

ROOT = Path(__file__).resolve().parents[1]
WRITE_URL_VAR = "METRICS_WRITE_DATABASE_URL"
LOCAL_URL = f"sqlite:///{ROOT / 'data/db/metrics/metrics.db'}"


class Run(BaseModel):
    """One test, eval or workflow run."""

    id: str
    type: str  # "unit_tests", "integration_tests", "evals" or "workflow_run"
    target: str  # what ran, e.g. "all" or "clients/llm"
    branch: str
    commit_sha: str
    status: Literal["running", "passed", "failed"]
    started_at: datetime
    duration_seconds: float | None = None  # None while running
    cost_usd: float | None = None  # what the whole run cost; None if not reported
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
    """How many tests of one client, component or workflow passed and failed."""

    __test__ = False  # not a test class

    run_id: str
    kind: Literal["client", "component", "workflow"]
    name: str
    passed: int
    failed: int  # includes tests that crashed


class Measurement(BaseModel):
    """One number a run measured, such as an average score, time or cost."""

    run_id: str
    kind: Literal["client", "component", "workflow"]
    name: str
    metric: str  # as in the README, e.g. "Correct" or "cost_usd"
    value: float  # scores are 0 to 1
    target: float | None  # the README's target at the time; None if it had none


def open_store() -> Database:
    """The metrics database: ``METRICS_WRITE_DATABASE_URL`` if set, else a local SQLite file."""
    db = Database(os.environ.get(WRITE_URL_VAR) or LOCAL_URL)
    db.ensure_table("runs", Run, key="id")
    db.ensure_table("coverage", Coverage, key=("run_id", "kind", "name"))
    db.ensure_table("test_results", TestResults, key=("run_id", "kind", "name"))
    db.ensure_table("measurements", Measurement, key=("run_id", "kind", "name", "metric"))
    return db


def key(run: Run, folder: str) -> dict[str, str]:
    """The columns that say which run and which folder, such as ``clients/llm``, a row is for."""
    kind, name = folder.split("/")
    return {"run_id": run.id, "kind": kind.removesuffix("s"), "name": name}


def save_measurements(db: Database, run: Run, folder: str, values: Mapping[str, float]) -> None:
    """Save each number with its current target from the folder's README."""
    readme = (ROOT / folder / "README.md").read_text(encoding="utf-8")
    metrics = read_section(readme, "Evals").metrics
    # A workflow's cost target is for a full run, not for one eval case or integration test.
    if run.type == "workflow_run" or not folder.startswith("workflows/"):
        metrics += read_section(readme, "Cost metrics").metrics
    targets = {metric.name: metric.target for metric in metrics}
    db.upsert(
        "measurements",
        [
            Measurement(**key(run, folder), metric=name, value=value, target=targets.get(name))
            for name, value in values.items()
        ],
    )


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
    db.engine.dispose()  # a hosted database drops connections left idle during a long run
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
