"""Run the integration tests of one client, component or workflow: ``make integration-test
name=database``. They call real, often paid services, so nothing runs them automatically."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from tests.folders import CHECKS, ROOT, find


def command(folder: Path) -> list[str]:
    tests = folder / CHECKS["integration-test"][0]
    return [sys.executable, "-m", "pytest", "-v", "-m", "integration", str(tests)]


if __name__ == "__main__":
    folder = find(" ".join(sys.argv[1:]), "integration-test")
    raise SystemExit(subprocess.run(command(folder), cwd=ROOT).returncode)
