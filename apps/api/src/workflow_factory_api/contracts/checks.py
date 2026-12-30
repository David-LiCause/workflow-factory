"""Contract of the Integration tests, Evals and Cost metrics tabs. Mirrored in
`apps/web/src/api/checks.ts`."""

from datetime import UTC, datetime
from typing import Literal

from pydantic import BaseModel, field_validator

Tab = Literal["integration", "evals", "cost"]
Check = Literal["integration_tests", "evals", "workflow_run"]  # the run's type in the database


class CheckRun(BaseModel):
    """The latest finished run that saved results."""

    status: Literal["passed", "failed"]
    tests_passed: int | None  # integration tests only
    tests_failed: int | None
    cases: int | None  # evals only
    crashed_cases: int | None
    errors: int | None  # full workflow runs only: problems it recorded but got past
    duration_seconds: float | None
    cost_usd: float | None  # of the whole run; None if it reported none
    branch: str
    commit_sha: str
    actions_url: str | None  # the run on GitHub Actions; None if it ran elsewhere
    run_at: datetime

    @field_validator("run_at")
    @classmethod
    def _utc(cls, value: datetime) -> datetime:
        """SQLite drops the time zone; saved times are always UTC."""
        return value if value.tzinfo else value.replace(tzinfo=UTC)


class MetricResult(BaseModel):
    """One row of the README's Evals or Cost metrics table, with its latest value."""

    name: str
    measures: str
    target_text: str  # as written in the README, e.g. "90%" or "TBD"
    value: float | None  # None if the latest run didn't measure it; scores are 0 to 1
    missed: bool  # the value misses the target


class CheckReport(BaseModel):
    check: Check  # what this tab's button runs, and where its results come from
    not_applicable: str | None  # the README's reason, if this doesn't apply
    disabled: str | None  # what the README says is disabled for now, and why
    all_disabled: bool  # nothing on this tab runs
    metrics: list[MetricResult]  # empty for integration tests
    latest: CheckRun | None  # None until a run has saved results
    can_run: bool
