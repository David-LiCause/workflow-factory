"""Run the integration tests of one client, component or workflow, and save how many passed and
what they cost: ``make integration-test name=database``. They call real, often paid services, so
nothing runs them automatically.

Tests report a cost with pytest's ``record_property("cost_usd", ...)``. Adding a label, such as
``"cost_usd, easy"``, averages those tests separately. Saves to a local SQLite file, or to Supabase
from GitHub Actions.

Exits with 1 if a test failed, and 2 if the tests couldn't run at all.
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

from utils.folders import CHECKS, ROOT, find
from utils.metrics.store import (
    WRITE_URL_VAR,
    TestResults,
    key,
    open_store,
    record_run,
    save_measurements,
)
from utils.run_coverage import CouldNotRun, TestsFailed, count_tests


def command(folder: Path, report: Path) -> list[str]:
    tests = folder / CHECKS["integration-test"][0]
    return [
        *(sys.executable, "-m", "pytest", "-v", "-m", "integration"),
        *(f"--junitxml={report}", str(tests)),
    ]


def run_tests(folder: Path) -> str:
    """Run the tests, printing pytest's output as it goes. Returns the JUnit report."""
    with tempfile.TemporaryDirectory() as tmp:
        report = Path(tmp) / "tests.xml"
        # The tests don't need the metrics database login, so they don't get it.
        env = {k: v for k, v in os.environ.items() if k != WRITE_URL_VAR}
        code = subprocess.run(command(folder, report), cwd=ROOT, env=env).returncode
        if code not in (0, 1):  # 1: some tests failed
            raise CouldNotRun
        return report.read_text()


def costs(junit: str) -> dict[str, list[float]]:
    """Every cost the tests reported, by name."""
    found: dict[str, list[float]] = {}
    for item in ET.fromstring(junit).iter("property"):
        if item.get("name").startswith("cost_usd"):
            found.setdefault(item.get("name"), []).append(float(item.get("value")))
    return found


def main(name: str) -> int:
    path = find(name, "integration-test")
    folder = path.relative_to(ROOT).as_posix()
    db = open_store()
    try:
        with record_run(db, type="integration_tests", target=folder) as run:
            junit = run_tests(path)
            passed, failed = count_tests(junit)
            if not passed + failed:  # every test is marked as skipped
                raise CouldNotRun
            db.upsert(
                "test_results", [TestResults(**key(run, folder), passed=passed, failed=failed)]
            )
            if reported := costs(junit):
                run.cost_usd = sum(sum(values) for values in reported.values())
                averages = {name: sum(v) / len(v) for name, v in reported.items()}
                save_measurements(db, run, folder, averages)
                print(f"Cost: ${run.cost_usd:.4f}")
            if failed:
                raise TestsFailed
    except TestsFailed:
        print("Some tests failed. Saved the results.")
        return 1
    except CouldNotRun:
        print(
            "No tests ran: they're disabled, or pytest couldn't start. "
            "Saved the run as failed, without results."
        )
        return 2
    finally:
        db.close()
    print("Saved the results.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(" ".join(sys.argv[1:]).strip()))
