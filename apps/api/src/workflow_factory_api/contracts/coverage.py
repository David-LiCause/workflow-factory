"""Test coverage contract. Mirrored in `apps/web/src/api/coverage.ts`."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel

Kind = Literal["client", "component", "workflow"]


class CoverageRun(BaseModel):
    """What the unit tests covered in one run."""

    percent: float
    lines_covered: int
    lines_total: int
    branch: str
    commit_sha: str
    run_at: datetime


class CoverageReport(BaseModel):
    kind: Kind
    name: str  # folder name, e.g. "web_scraper" or "irl-events-digest"
    latest: CoverageRun | None  # None until a run has been saved
