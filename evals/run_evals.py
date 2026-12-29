"""Run the evals of one component or workflow: ``make evals name=web_research``. They call real,
often paid services, so nothing runs them automatically."""

from __future__ import annotations

import runpy
import sys
from pathlib import Path
from typing import Any

from tests.folders import ROOT, check_files, find


def summary(report: Any) -> str:
    """Cases run, average scores and total cost of a pydantic-evals report."""
    done, failed = report.cases, report.failures
    lines = [f"Cases: {len(done) + len(failed)}" + (f" ({len(failed)} crashed)" if failed else "")]
    values: dict[str, list[float]] = {}
    for case in done:
        for name, result in {**case.scores, **case.assertions}.items():
            values.setdefault(name, []).append(float(result.value))
    lines += [f"{name}: {sum(v) / len(v):.0%}" for name, v in values.items()]
    costs = [case.metrics["cost_usd"] for case in done if "cost_usd" in case.metrics]
    cost = f"${sum(costs):.4f}" if costs else "not reported"
    lines.append(f"Cost: {cost}")
    if failed:
        lines.append("Scores and cost leave out the crashed cases.")
    return "\n".join(lines)


def run_evals(folder: Path) -> int:
    """Run each eval file as a script (it prints its own table), then print a summary."""
    crashed = False
    for file in check_files(folder, "evals"):
        report = runpy.run_path(str(file), run_name="__main__")["report"]
        print(f"\n{file.relative_to(ROOT)}\n{summary(report)}")
        crashed = crashed or bool(report.failures)
    return int(crashed)


if __name__ == "__main__":
    raise SystemExit(run_evals(find(" ".join(sys.argv[1:]), "evals")))
