"""Integration tests, evals and cost routes: the latest results of a client, component or workflow,
and running those checks on GitHub Actions. They cost money, so they only run when asked."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Annotated, Any

import sqlalchemy as sa
from fastapi import APIRouter, Header, HTTPException

from utils.metrics.readme import Metric, lower_is_better, read_section
from workflow_factory_api import github
from workflow_factory_api.contracts.checks import Check, CheckReport, CheckRun, MetricResult, Tab
from workflow_factory_api.contracts.coverage import Kind, TestRun
from workflow_factory_api.routes import coverage
from workflow_factory_api.routes.coverage import Root
from workflow_factory_api.workflows import database

log = logging.getLogger(__name__)
router = APIRouter(prefix="/checks", tags=["checks"])

SECTIONS: dict[Tab, str] = {
    "integration": "Integration tests",
    "evals": "Evals",
    "cost": "Cost metrics",
}
FILES: dict[Check, str] = {
    "integration_tests": "tests/integration/test_*.py",
    "evals": "evals/eval_*.py",
    "workflow_run": "README.md",  # every workflow can run
}


def _check_for(tab: Tab, kind: Kind, folder: Path) -> Check:
    """What a tab runs. A workflow's cost comes from a full run. A component's comes from its
    evals, or its integration tests if it has none."""
    if tab == "integration":
        return "integration_tests"
    if tab == "evals":
        return "evals"
    if kind == "workflow":
        return "workflow_run"
    return "evals" if any(folder.glob(FILES["evals"])) else "integration_tests"


def _latest(
    url: str, check: Check, folder: str, branch: str | None
) -> tuple[CheckRun | None, dict[str, float]]:
    """The latest finished run that saved results, and what it measured."""
    with database.connect(url) as conn:
        # A database from before these checks has no measurements table.
        if conn is None or "measurements" not in database.table_names(conn):
            return None, {}
        on_branch = "and r.branch = :branch" if branch else ""
        query = f"""
            select r.id, r.status, r.duration_seconds, r.cost_usd, r.branch, r.commit_sha,
                r.actions_url, r.started_at as run_at,
                t.passed as tests_passed, t.failed as tests_failed
            from runs r left join test_results t on t.run_id = r.id
            where r.type = :check and r.target = :folder and r.status <> 'running' {on_branch}
                and (t.run_id is not null
                    or exists (select 1 from measurements m where m.run_id = r.id))
            order by r.started_at desc limit 1
        """
        params: dict[str, Any] = {"check": check, "folder": folder}
        if branch:
            params["branch"] = branch
        run = conn.execute(sa.text(query), params).mappings().first()
        if run is None:
            return None, {}
        query = "select metric, value from measurements where run_id = :id"
        rows = conn.execute(sa.text(query), {"id": run["id"]}).all()
    values = {metric: value for metric, value in rows}
    counts = {name: values.get(name) for name in ("cases", "crashed_cases", "errors")}
    return CheckRun(**{k: v for k, v in run.items() if k != "id"}, **counts), values


def _result(metric: Metric, value: float | None) -> MetricResult:
    missed = False
    if value is not None and metric.target is not None:
        over = lower_is_better(metric.name)
        missed = value > metric.target if over else value < metric.target
    return MetricResult(
        name=metric.name,
        measures=metric.measures,
        target_text=metric.target_text,
        value=value,
        missed=missed,
    )


@router.get("/{kind}/{name}/{tab}", response_model=CheckReport)
def get_report(kind: Kind, name: str, tab: Tab, root: Root) -> CheckReport:
    """The latest results on main, from the shared database. Without one, your latest local run."""
    coverage.check_name(kind, name, root)
    folder = root / f"{kind}s" / name
    readme = folder / "README.md"
    text = readme.read_text(encoding="utf-8") if readme.is_file() else ""
    section = read_section(text, SECTIONS[tab])
    check = _check_for(tab, kind, folder)
    latest, values = None, {}
    off = section.not_applicable is not None or section.all_disabled
    if not off:
        with coverage.metrics_database(root) as (url, branch):
            latest, values = _latest(url, check, f"{kind}s/{name}", branch)
    return CheckReport(
        check=check,
        not_applicable=section.not_applicable,
        disabled=section.disabled,
        all_disabled=section.all_disabled,
        metrics=[_result(m, values.get(m.name)) for m in section.metrics],
        latest=latest,
        can_run=coverage.can_run() and not off and any(folder.glob(FILES[check])),
    )


@router.get("/{kind}/{name}/{tab}/runs/latest", response_model=TestRun | None)
def get_latest_run(kind: Kind, name: str, tab: Tab, root: Root) -> TestRun | None:
    """The latest run started for this tab's check."""
    coverage.check_name(kind, name, root)
    if not coverage.can_run():
        return None
    check = _check_for(tab, kind, root / f"{kind}s" / name)
    try:
        return github.latest(root, f"{kind}s/{name}", check)
    except github.GitHubError as exc:
        raise HTTPException(502, str(exc)) from None


@router.post("/{kind}/{name}/{tab}/runs", response_model=TestRun)
def start_run(
    kind: Kind,
    name: str,
    tab: Tab,
    root: Root,
    sec_fetch_site: Annotated[str | None, Header()] = None,
) -> TestRun:
    """Run this tab's check on GitHub Actions, on main. This can cost money."""
    coverage.check_may_run(sec_fetch_site)
    report = get_report(kind, name, tab, root)
    if not report.can_run:
        raise HTTPException(404, f"{name} has nothing to run for this tab.")
    try:
        return github.start(root, f"{kind}s/{name}", report.check)
    except github.GitHubError as exc:
        raise HTTPException(502, str(exc)) from None
