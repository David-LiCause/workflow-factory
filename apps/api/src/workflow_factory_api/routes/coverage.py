"""Test coverage routes: the latest unit test results of a client, component or workflow, and
running its tests on GitHub Actions, which saves the new results to the metrics database."""

from __future__ import annotations

import logging
import os
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Annotated

import sqlalchemy as sa
from fastapi import APIRouter, Depends, Header, HTTPException

import clients as clients_pkg
import components as components_pkg
from utils.metrics.dependencies import used_by
from workflow_factory_api import catalog, github
from workflow_factory_api.contracts.coverage import (
    CoveragePart,
    CoverageReport,
    CoverageRun,
    Kind,
    TestRun,
)
from workflow_factory_api.workflows import database, registry

log = logging.getLogger(__name__)
router = APIRouter(prefix="/coverage", tags=["coverage"])

URL_VAR = "METRICS_DATABASE_URL"
CAN_RUN_VAR = "ALLOW_TEST_RUNS"  # set by `make app`; a hosted app needs a login first
LOCAL_URL = "sqlite:///data/db/metrics/metrics.db"

_JOIN_TESTS = (
    "left join test_results t on t.run_id = c.run_id and t.kind = c.kind and t.name = c.name"
)

Root = Annotated[Path, Depends(registry.workspace_root)]


def _names(kind: Kind, root: Path) -> list[str]:
    if kind == "workflow":
        return [entry.project for entry in registry.load_registry(root).values()]
    return catalog.entry_names(clients_pkg if kind == "client" else components_pkg)


def check_name(kind: Kind, name: str, root: Path) -> None:
    if name not in _names(kind, root):
        raise HTTPException(404, f"Unknown {kind}: {name}")


def _latest(
    url: str, folders: list[tuple[Kind, str]], branch: str | None = None
) -> CoverageRun | None:
    """The latest finished run with results for the first folder, adding up all of them."""
    kind, name = folders[0]
    with database.connect(url) as conn:
        if conn is None:
            return None
        on_branch = "and r.branch = :branch" if branch else ""
        query = f"""
            select r.id, r.branch, r.commit_sha, r.actions_url, r.started_at as run_at
            from coverage c join runs r on r.id = c.run_id
            where c.kind = :kind and c.name = :name and r.status <> 'running' {on_branch}
            order by r.started_at desc limit 1
        """
        params = {"kind": kind, "name": name} | ({"branch": branch} if branch else {})
        run = conn.execute(sa.text(query), params).mappings().first()
        if run is None:
            return None
        # An older local file has no test_results table.
        counted = "test_results" in database.table_names(conn)
        query = f"""
            select c.kind, c.name, c.percent, c.lines_covered, c.lines_total,
                {"t.passed" if counted else "null"} as tests_passed,
                {"t.failed" if counted else "null"} as tests_failed
            from coverage c {_JOIN_TESTS if counted else ""}
            where c.run_id = :run_id
        """
        rows = conn.execute(sa.text(query), {"run_id": run["id"]}).mappings().all()
    saved = {(row["kind"], row["name"]): CoveragePart.model_validate(dict(row)) for row in rows}
    parts = [saved[folder] for folder in folders if folder in saved]
    covered, total = sum(p.lines_covered for p in parts), sum(p.lines_total for p in parts)
    return CoverageRun(
        percent=round(100 * covered / total, 2),
        lines_covered=covered,
        lines_total=total,
        tests_passed=_sum([p.tests_passed for p in parts]),
        tests_failed=_sum([p.tests_failed for p in parts]),
        branch=run["branch"],
        commit_sha=run["commit_sha"],
        actions_url=run["actions_url"],
        run_at=run["run_at"],
        parts=parts if kind == "workflow" else [],
    )


def _sum(counts: list[int | None]) -> int | None:
    """The total, or None if any part wasn't counted."""
    return None if None in counts else sum(counts)


def _folders(kind: Kind, name: str, root: Path) -> list[tuple[Kind, str]]:
    """This folder, and for a workflow the clients and components it uses."""
    used = used_by(root, f"workflows/{name}") if kind == "workflow" else []
    return [(kind, name), *((k.removesuffix("s"), n) for k, n in (p.split("/") for p in used))]


def can_run() -> bool:
    """Only with a shared database: that is where GitHub Actions saves results."""
    return os.environ.get(CAN_RUN_VAR) == "1" and bool(os.environ.get(URL_VAR))


def check_may_run(sec_fetch_site: str | None) -> None:
    """Refuse to start a run from a hosted app or another website."""
    if not can_run():
        raise HTTPException(403, f"Needs an app started with `make app`, and {URL_VAR} in .env.")
    if sec_fetch_site == "cross-site":  # another website open in the same browser
        raise HTTPException(403, "Tests can only be run from the app itself.")


@contextmanager
def metrics_database(root: Path) -> Iterator[tuple[str, str | None]]:
    """Where to read results, and the branch to show: main in the shared database or, without one,
    any branch in your local file. Answers 503 if it can't be read."""
    shared = os.environ.get(URL_VAR)
    try:
        yield registry.resolve_database_url(shared or LOCAL_URL, root), "main" if shared else None
    except sa.exc.SQLAlchemyError as exc:
        log.warning("Can't read the metrics database: %s", getattr(exc, "orig", type(exc)))
        raise HTTPException(
            503, "Can't read the metrics database. If it's on Supabase, it may be paused."
        ) from None


@router.get("/{kind}/{name}", response_model=CoverageReport)
def get_coverage(kind: Kind, name: str, root: Root) -> CoverageReport:
    """The latest results on main, from the shared database. Without one, your latest local run."""
    check_name(kind, name, root)
    with metrics_database(root) as (url, branch):
        latest = _latest(url, _folders(kind, name, root), branch)
    return CoverageReport(kind=kind, name=name, latest=latest, can_run=can_run())


@router.get("/{kind}/{name}/runs/latest", response_model=TestRun | None)
def get_latest_run(kind: Kind, name: str, root: Root) -> TestRun | None:
    """The latest run started for this client, component or workflow alone."""
    check_name(kind, name, root)
    if not can_run():
        return None
    try:
        return github.latest(root, f"{kind}s/{name}")
    except github.GitHubError as exc:
        raise HTTPException(502, str(exc)) from None


@router.post("/{kind}/{name}/runs", response_model=TestRun)
def start_run(
    kind: Kind, name: str, root: Root, sec_fetch_site: Annotated[str | None, Header()] = None
) -> TestRun:
    """Run this client, component or workflow's unit tests on GitHub Actions, on main. A workflow
    also runs those of the clients and components it uses."""
    check_may_run(sec_fetch_site)
    check_name(kind, name, root)
    try:
        return github.start(root, f"{kind}s/{name}")
    except github.GitHubError as exc:
        raise HTTPException(502, str(exc)) from None
