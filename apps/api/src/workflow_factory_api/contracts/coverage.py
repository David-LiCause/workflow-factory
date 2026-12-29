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
    latest: CoverageRun | None  # None until a run has been saved
    can_run: bool  # whether POST .../runs works


class TestRun(BaseModel):
    """A run of the unit test job on GitHub Actions."""

    __test__ = False  # not a test class

    id: int
    status: Literal["running", "completed"]  # "running" includes waiting to start
    url: str
    started_at: datetime
