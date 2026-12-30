"""Run the evals of one component or workflow, and save the scores, time and cost:
``make evals name=web_research``. They call real, often paid services, so nothing runs them
automatically. Saves to a local SQLite file, or to Supabase from GitHub Actions.

Exits with 1 if a case crashed. A score below its target doesn't count as a failure.
"""

from __future__ import annotations

import os
import runpy
import sys
from collections.abc import Sequence
from typing import Any

from utils.folders import ROOT, check_files, find
from utils.metrics.store import WRITE_URL_VAR, open_store, record_run, save_measurements


class CasesCrashed(Exception):
    """At least one case or evaluator crashed. The results are saved."""


def measure(reports: Sequence[Any]) -> tuple[dict[str, float], float | None]:
    """The averages per case from pydantic-evals reports, and the total cost if it was reported.
    Scores, time and cost leave out crashed cases."""
    done = [case for report in reports for case in report.cases]
    crashed = sum(len(report.failures) for report in reports)
    crashed += sum(bool(case.evaluator_failures) for case in done)
    found: dict[str, list[float]] = {}
    for case in done:
        for name, result in {**case.scores, **case.assertions}.items():
            found.setdefault(name, []).append(float(result.value))
        found.setdefault("duration_s", []).append(case.task_duration)
        if "cost_usd" in case.metrics:
            found.setdefault("cost_usd", []).append(case.metrics["cost_usd"])
    values = {name: sum(v) / len(v) for name, v in found.items()}
    values["cases"] = len(done) + sum(len(report.failures) for report in reports)
    values["crashed_cases"] = crashed
    return values, sum(found["cost_usd"]) if "cost_usd" in found else None


def summary(values: dict[str, float], cost: float | None) -> str:
    crashed = int(values["crashed_cases"])
    lines = [f"Cases: {int(values['cases'])}" + (f" ({crashed} crashed)" if crashed else "")]
    shown = {"cases", "crashed_cases", "duration_s", "cost_usd"}
    lines += [f"{name}: {value:.0%}" for name, value in values.items() if name not in shown]
    if "duration_s" in values:
        lines.append(f"Time per case: {values['duration_s']:.1f} s")
    lines.append(f"Cost: ${cost:.4f}" if cost is not None else "Cost: not reported")
    if crashed:
        lines.append("Scores, time and cost leave out what crashed.")
    return "\n".join(lines)


def main(name: str) -> int:
    path = find(name, "evals")
    folder = path.relative_to(ROOT).as_posix()
    db = open_store()
    os.environ.pop(WRITE_URL_VAR, None)  # the evals don't need the metrics database login
    try:
        with record_run(db, type="evals", target=folder) as run:
            # Each file runs as a script and prints its own table. It reads case names from its
            # arguments, so clear ours.
            sys.argv = sys.argv[:1]
            files = check_files(path, "evals")
            reports = [runpy.run_path(str(f), run_name="__main__")["report"] for f in files]
            values, run.cost_usd = measure(reports)
            save_measurements(db, run, folder, values)
            print(f"\n{folder}\n{summary(values, run.cost_usd)}")
            if values["crashed_cases"]:
                raise CasesCrashed
    except CasesCrashed:
        print("Some cases crashed. Saved the results.")
        return 1
    finally:
        db.close()
    print("Saved the results.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(" ".join(sys.argv[1:]).strip()))
