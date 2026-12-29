"""Test coverage route: the latest coverage of a client, component or workflow, from the metrics
database that `make coverage` writes to."""

from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Annotated

import sqlalchemy as sa
from fastapi import APIRouter, Depends, HTTPException

import clients as clients_pkg
import components as components_pkg
from workflow_factory_api import catalog
from workflow_factory_api.contracts.coverage import CoverageReport, CoverageRun, Kind
from workflow_factory_api.workflows import database, registry

log = logging.getLogger(__name__)
router = APIRouter(prefix="/coverage", tags=["coverage"])

URL_VAR = "METRICS_DATABASE_URL"
LOCAL_URL = "sqlite:///data/db/metrics/metrics.db"

Root = Annotated[Path, Depends(registry.workspace_root)]

_LATEST = """
    select c.percent, c.lines_covered, c.lines_total, r.branch, r.commit_sha, r.started_at as run_at
    from coverage c join runs r on r.id = c.run_id
    where c.kind = :kind and c.name = :name and r.status = 'passed' {branch}
    order by r.started_at desc limit 1
"""


def _names(kind: Kind, root: Path) -> list[str]:
    if kind == "workflow":
        return [entry.project for entry in registry.load_registry(root).values()]
    return catalog.entry_names(clients_pkg if kind == "client" else components_pkg)


@router.get("/{kind}/{name}", response_model=CoverageReport)
def get_coverage(kind: Kind, name: str, root: Root) -> CoverageReport:
    if name not in _names(kind, root):
        raise HTTPException(404, f"Unknown {kind}: {name}")
    url = registry.resolve_database_url(os.environ.get(URL_VAR) or LOCAL_URL, root)
    # The shared database shows main. A local file shows your latest run, whatever its branch.
    query = _LATEST.format(branch="" if url.startswith("sqlite") else "and r.branch = 'main'")
    try:
        with database.connect(url) as conn:
            row = conn and conn.execute(sa.text(query), {"kind": kind, "name": name}).first()
    except sa.exc.OperationalError as exc:
        log.warning("Can't read the metrics database: %s", exc.orig)
        raise HTTPException(
            503, "Can't reach the metrics database. If it's on Supabase, it may be paused."
        ) from None
    latest = CoverageRun.model_validate(dict(row._mapping)) if row else None
    return CoverageReport(kind=kind, name=name, latest=latest)
