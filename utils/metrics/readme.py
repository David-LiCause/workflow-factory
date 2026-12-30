"""Read the metrics and targets in a README's Evals and Cost metrics tables."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

_NOT_APPLICABLE = re.compile(r"\*\*Not applicable:\*\*\s*(.+?)(?:\n\s*\n|\Z)", re.DOTALL)
_DISABLED = re.compile(r"^\*\*Disabled for now:\*\*\s*(.+?)(?:\n\s*\n|\Z)", re.DOTALL | re.M)
_TARGET = re.compile(r"\$?(\d+(?:\.\d+)?)\s*(%|s)?")


@dataclass
class Metric:
    name: str  # as saved in the metrics database, e.g. "Correct" or "cost_usd, easy"
    measures: str
    target_text: str  # as written, e.g. "90%" or "TBD"

    @property
    def target(self) -> float | None:
        """The target as a number (90% is 0.9), or None if it isn't one."""
        match = _TARGET.fullmatch(self.target_text)
        if not match:
            return None
        return float(match[1]) / (100 if match[2] == "%" else 1)


@dataclass
class Section:
    metrics: list[Metric] = field(default_factory=list)
    not_applicable: str | None = None  # the reason, if the section says it doesn't apply
    disabled: str | None = None  # what is disabled for now, and why
    all_disabled: bool = False  # the section starts by saying so, so nothing in it runs


def read_section(readme: str, heading: str) -> Section:
    """The section under ``## heading``; empty if the README doesn't have it."""
    found = re.search(rf"^## {re.escape(heading)}\n(.*?)(?=^## |\Z)", readme, re.DOTALL | re.M)
    body = found[1].strip() if found else ""
    if reason := _NOT_APPLICABLE.match(body):
        return Section(not_applicable=" ".join(reason[1].split()))
    disabled = _DISABLED.search(body)
    metrics, in_table = [], False
    for line in body.splitlines():
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if cells == ["Metric", "What it measures", "Target"]:
            in_table = True
        elif not line.startswith("|"):
            in_table = False
        elif in_table and len(cells) == 3 and set(cells[0]) != {"-"}:
            metrics.append(Metric(cells[0].replace("`", ""), cells[1], cells[2]))
    return Section(
        metrics=metrics,
        disabled=" ".join(disabled[1].split()) if disabled else None,
        all_disabled=bool(disabled and disabled.start() == 0),
    )


def lower_is_better(name: str) -> bool:
    """Costs and times should stay under their target; scores should reach it."""
    return name.startswith(("cost_usd", "duration_s"))
