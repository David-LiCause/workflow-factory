"""Test coverage contract. Mirrored in `apps/web/src/api/coverage.ts`."""

from datetime import UTC, datetime
from typing import Literal

from pydantic import BaseModel, field_validator

Kind = Literal["client", "component", "workflow"]


class CoverageRun(BaseModel):
    """One run of a client, component or workflow's unit tests."""

    percent: float
    lines_covered: int
    lines_total: int
    tests_passed: int | None  # None for runs saved before tests were counted
    tests_failed: int | None
    branch: str
    commit_sha: str
    run_at: datetime

    @field_validator("run_at")
    @classmethod
    def _utc(cls, value: datetime) -> datetime:
        """SQLite drops the time zone; saved times are always UTC."""
        return value if value.tzinfo else value.replace(tzinfo=UTC)


class CoverageReport(BaseModel):
    kind: Kind
    name: str  # folder name, e.g. "web_scraper" or "irl-events-digest"
    main: CoverageRun | None  # latest run on main, from the shared metrics database
    main_error: str | None  # why `main` can't be read, if it can't
    local: CoverageRun | None  # latest run on this machine
    can_run: bool  # whether POST .../runs works: only in a local app
