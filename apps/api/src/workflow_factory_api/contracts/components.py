"""Component evals contracts. Mirrored in `apps/web/src/api/components.ts`.

The catalog itself (summaries and details) uses `contracts/catalog.py`.
"""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class EvalResult(BaseModel):
    name: str
    score: float
    passed: bool
    run_at: datetime


class ComponentEvals(BaseModel):
    """`status` is "not_built" until an evals package exists; `message` says what's missing."""

    component: str
    status: Literal["not_built", "ok"]
    message: str
    results: list[EvalResult]
