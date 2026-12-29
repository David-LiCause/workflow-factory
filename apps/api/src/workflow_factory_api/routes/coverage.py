"""Test coverage routes: the latest unit test results of a client, component or workflow, and
running its tests on this machine.

Results come from two databases that `make coverage` writes to: the shared one (main, saved by
GitHub Actions) and a local SQLite file (your own runs).
"""

from __future__ import annotations

import logging
import os
import subprocess
import sys
import threading
from pathlib import Path
from typing import Annotated

import sqlalchemy as sa
from dotenv import dotenv_values
from fastapi import APIRouter, Depends, Header, HTTPException

import clients as clients_pkg
import components as components_pkg
from workflow_factory_api import catalog
from workflow_factory_api.contracts.coverage import CoverageReport, CoverageRun, Kind
from workflow_factory_api.workflows import database, registry

log = logging.getLogger(__name__)
router = APIRouter(prefix="/coverage", tags=["coverage"])

URL_VAR = "METRICS_DATABASE_URL"
WRITE_URL_VAR = "METRICS_WRITE_DATABASE_URL"
CAN_RUN_VAR = "ALLOW_TEST_RUNS"  # set by `make app`; never set it on a hosted app
LOCAL_URL = "sqlite:///data/db/metrics/metrics.db"
TIMEOUT_SECONDS = 300

Root = Annotated[Path, Depends(registry.workspace_root)]
_running = threading.Lock()


def _names(kind: Kind, root: Path) -> list[str]:
    if kind == "workflow":
        return [entry.project for entry in registry.load_registry(root).values()]
    return catalog.entry_names(clients_pkg if kind == "client" else components_pkg)


def _check_name(kind: Kind, name: str, root: Path) -> None:
    if name not in _names(kind, root):
        raise HTTPException(404, f"Unknown {kind}: {name}")


def _latest(url: str, kind: Kind, name: str, branch: str | None = None) -> CoverageRun | None:
    """The latest finished run with results for this client, component or workflow."""
    with database.connect(url) as conn:
        if conn is None:
            return None
        # Before its migration is applied, or in an older local file, test_results is missing.
        counted = "test_results" in database.table_names(conn)
        counts = "t.passed" if counted else "null", "t.failed" if counted else "null"
        join = (
            "left join test_results t"
            " on t.run_id = c.run_id and t.kind = c.kind and t.name = c.name"
        )
        query = f"""
            select c.percent, c.lines_covered, c.lines_total, r.branch, r.commit_sha,
                r.started_at as run_at,
                {counts[0]} as tests_passed, {counts[1]} as tests_failed
            from coverage c join runs r on r.id = c.run_id {join if counted else ""}
            where c.kind = :kind and c.name = :name and r.status <> 'running'
                {"and r.branch = :branch" if branch else ""}
            order by r.started_at desc limit 1
        """
        params = {"kind": kind, "name": name} | ({"branch": branch} if branch else {})
        row = conn.execute(sa.text(query), params).mappings().first()
    return CoverageRun.model_validate(dict(row)) if row else None


def _can_run() -> bool:
    return os.environ.get(CAN_RUN_VAR) == "1"


def _report(kind: Kind, name: str, root: Path) -> CoverageReport:
    main, main_error = None, None
    if url := os.environ.get(URL_VAR):
        try:
            main = _latest(registry.resolve_database_url(url, root), kind, name, branch="main")
        except sa.exc.SQLAlchemyError as exc:
            log.warning("Can't read the metrics database: %s", getattr(exc, "orig", type(exc)))
            main_error = "Can't read the metrics database. If it's on Supabase, it may be paused."
    else:
        main_error = f"Set {URL_VAR} in .env to see results from main."
    return CoverageReport(
        kind=kind,
        name=name,
        main=main,
        main_error=main_error,
        local=_latest(registry.resolve_database_url(LOCAL_URL, root), kind, name),
        can_run=_can_run(),
    )


@router.get("/{kind}/{name}", response_model=CoverageReport)
def get_coverage(kind: Kind, name: str, root: Root) -> CoverageReport:
    _check_name(kind, name, root)
    return _report(kind, name, root)


@router.post("/{kind}/{name}/runs", response_model=CoverageReport)
def run_tests(
    kind: Kind, name: str, root: Root, sec_fetch_site: Annotated[str | None, Header()] = None
) -> CoverageReport:
    """Run this client, component or workflow's unit tests, save the results locally, and return
    the new report. Tests that fail are a normal result, not an error."""
    if not _can_run():
        raise HTTPException(403, "Tests can only be run from an app started with `make app`.")
    if sec_fetch_site == "cross-site":  # another website open in the same browser
        raise HTTPException(403, "Tests can only be run from the app itself.")
    _check_name(kind, name, root)
    if not _running.acquire(blocking=False):
        raise HTTPException(409, "Other tests are already running. Try again when they finish.")
    try:
        # Without the settings from .env, so tests can't reach real data or keys, and results
        # always go to the local file.
        hidden = {*dotenv_values(root / ".env"), WRITE_URL_VAR}
        env = {k: v for k, v in os.environ.items() if k not in hidden}
        command = [sys.executable, "-m", "tests.run_coverage", f"{kind}s/{name}"]
        done = subprocess.run(command, cwd=root, env=env, timeout=TIMEOUT_SECONDS)
    except subprocess.TimeoutExpired:
        raise HTTPException(504, "The tests took over 5 minutes, so they were stopped.") from None
    finally:
        _running.release()
    if done.returncode not in (0, 1):  # 1: some tests failed
        raise HTTPException(500, "The tests couldn't run. The terminal running the app shows why.")
    return _report(kind, name, root)
