"""Run the unit tests and save how much of each client, component and workflow they cover:
``make coverage``. Saves to a local SQLite file, or to Supabase from GitHub Actions."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

from metrics.store import WRITE_URL_VAR, Coverage, open_store, record_run
from tests.folders import KINDS, ROOT, targets


class TestsFailed(Exception):
    """The unit tests failed, so there is no coverage to save."""

    __test__ = False  # not a test class


def measure() -> dict[str, Any]:
    """Run the unit tests and return coverage.py's JSON report."""
    with tempfile.TemporaryDirectory() as tmp:
        report = Path(tmp) / "coverage.json"
        sources = [f"--cov={kind}" for kind in KINDS]
        command = [sys.executable, "-m", "pytest", "-q", *sources, f"--cov-report=json:{report}"]
        # The tests don't need the database login, so they don't get it.
        env = {k: v for k, v in os.environ.items() if k != WRITE_URL_VAR}
        env["COVERAGE_FILE"] = str(Path(tmp) / ".coverage")
        if subprocess.run(command, cwd=ROOT, env=env).returncode:
            raise TestsFailed
        return json.loads(report.read_text())


def by_folder(report: dict[str, Any], folders: list[str], run_id: str) -> list[Coverage]:
    """Total the report's lines for each folder, such as ``clients/llm``, leaving out its tests
    and evals."""
    totals = {folder: [0, 0] for folder in folders}
    for file, data in report["files"].items():
        parts = Path(file).parts
        folder = "/".join(parts[:2])
        if folder in totals and not {"tests", "evals"} & set(parts[2:]):
            totals[folder][0] += data["summary"]["covered_lines"]
            totals[folder][1] += data["summary"]["num_statements"]
    rows = []
    for folder, (covered, total) in totals.items():
        if not total:
            raise ValueError(f"No code was measured in {folder}")
        kind, name = folder.split("/")
        rows.append(
            Coverage(
                run_id=run_id,
                kind=kind.removesuffix("s"),
                name=name,
                lines_covered=covered,
                lines_total=total,
                percent=round(100 * covered / total, 2),
            )
        )
    return rows


def main() -> int:
    db = open_store()
    try:
        with record_run(db, type="unit_tests", target="all") as run:
            folders = [f.relative_to(ROOT).as_posix() for f in targets()]
            rows = by_folder(measure(), folders, run.id)
            db.upsert("coverage", rows)
    except TestsFailed:
        print("Unit tests failed. Saved the run as failed, without coverage.")
        return 1
    finally:
        db.close()
    for row in rows:
        print(f"{row.percent:6.1f}%  {row.kind:<9}  {row.name}")
    print(f"Saved coverage of {len(rows)} folders.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
