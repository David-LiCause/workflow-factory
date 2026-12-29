"""Run the unit tests and save the results of each client, component and workflow: how many tests
passed and failed, and how much of its code they cover.

``make coverage`` runs them all; ``make coverage name=llm`` runs one, and for a workflow also the
components and clients it uses. Each is measured by its own tests only.
Saves to a local SQLite file, or to Supabase from GitHub Actions.

Exits with 1 if a test failed, and 2 if tests couldn't run at all.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

from metrics.parts import used_by
from metrics.store import WRITE_URL_VAR, Coverage, TestResults, open_store, record_run
from tests.folders import ROOT, find, targets

WORKERS = min(4, os.cpu_count() or 1)


class TestsFailed(Exception):
    """At least one test failed. The results are saved."""

    __test__ = False  # not a test class


class CouldNotRun(Exception):
    """pytest stopped before giving results, for example on a broken import."""


@dataclass
class Measured:
    folder: str  # e.g. "clients/llm"
    passed: int
    failed: int
    lines_covered: int
    lines_total: int


def measure(folder: str) -> Measured:
    """Run one folder's unit tests with coverage. Prints pytest's output if a test fails."""
    with tempfile.TemporaryDirectory() as tmp:
        lines, tests = Path(tmp) / "coverage.json", Path(tmp) / "tests.xml"
        command = [
            *(sys.executable, "-m", "pytest", folder, "-q", "-p", "no:cacheprovider"),
            *(f"--cov={folder}", f"--cov-report=json:{lines}", f"--junitxml={tests}"),
        ]
        # The tests don't need the database login, so they don't get it.
        env = {k: v for k, v in os.environ.items() if k != WRITE_URL_VAR}
        env["COVERAGE_FILE"] = str(Path(tmp) / ".coverage")
        done = subprocess.run(command, cwd=ROOT, env=env, capture_output=True, text=True)
        if done.returncode:
            print(done.stdout + done.stderr)
        if done.returncode not in (0, 1):  # 1: some tests failed
            raise CouldNotRun(folder)
        return parse(folder, json.loads(lines.read_text()), tests.read_text())


def parse(folder: str, coverage: dict, junit: str) -> Measured:
    """Read coverage.py's JSON report (tests and evals are left out by pyproject.toml) and
    pytest's JUnit report."""
    suite = ET.fromstring(junit).find("testsuite")
    total, failures, errors, skipped = (
        int(suite.get(key)) for key in ("tests", "failures", "errors", "skipped")
    )
    if not coverage["totals"]["num_statements"]:
        raise ValueError(f"No code was measured in {folder}")
    return Measured(
        folder=folder,
        passed=total - failures - errors - skipped,
        failed=failures + errors,
        lines_covered=coverage["totals"]["covered_lines"],
        lines_total=coverage["totals"]["num_statements"],
    )


def rows(run_id: str, m: Measured) -> tuple[TestResults, Coverage]:
    kind, name = m.folder.split("/")
    key = {"run_id": run_id, "kind": kind.removesuffix("s"), "name": name}
    return (
        TestResults(**key, passed=m.passed, failed=m.failed),
        Coverage(
            **key,
            lines_covered=m.lines_covered,
            lines_total=m.lines_total,
            percent=round(100 * m.lines_covered / m.lines_total, 2),
        ),
    )


def main(name: str = "") -> int:
    chosen = [find(name, "coverage")] if name else targets()
    folders = [folder.relative_to(ROOT).as_posix() for folder in chosen]
    if name and folders[0].startswith("workflows/"):
        folders += used_by(ROOT, folders[0])
    db = open_store()
    try:
        with record_run(db, type="unit_tests", target=folders[0] if name else "all") as run:
            with ThreadPoolExecutor(WORKERS) as pool:
                measured = list(pool.map(measure, folders))
            results, coverage = zip(*(rows(run.id, m) for m in measured), strict=True)
            db.upsert("test_results", results)
            db.upsert("coverage", coverage)
            for m, c in zip(measured, coverage, strict=True):
                print(f"{m.folder:<40} {c.percent:5.1f}%  {m.passed} passed, {m.failed} failed")
            if any(m.failed for m in measured):
                raise TestsFailed
    except TestsFailed:
        print("Some tests failed. Saved the results.")
        return 1
    except CouldNotRun as exc:
        print(f"Couldn't run the tests of {exc}. Saved the run as failed, without results.")
        return 2
    finally:
        db.close()
    print(f"Saved the results of {len(measured)} folders.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(" ".join(sys.argv[1:]).strip()))
