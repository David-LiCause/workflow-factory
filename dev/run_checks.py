"""Run the evals or integration tests of one client, component or workflow, by hand.

``make evals name=web_research`` or ``make integration-test name=database``. Both call real, often
paid services, so nothing runs them automatically.
"""

from __future__ import annotations

import runpy
import subprocess
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
KINDS = ("clients", "components", "workflows")
CHECKS = {
    "evals": ("evals", "eval_*.py"),
    "integration-test": ("tests/integration", "test_*.py"),
}


def check_files(folder: Path, check: str) -> list[Path]:
    """The folder's eval or integration test files; empty if it has none."""
    subfolder, pattern = CHECKS[check]
    return sorted((folder / subfolder).glob(pattern))


def targets(root: Path) -> list[Path]:
    """Every client, component and workflow folder."""
    return [
        folder
        for kind in KINDS
        for folder in sorted((root / kind).glob("*"))
        if (folder / "README.md").is_file()
    ]


def find(name: str, check: str, root: Path = ROOT) -> Path:
    """The folder called ``name`` (``web_research`` or ``components/web_research``; ``-`` and ``_``
    are the same). Exits with a message if there isn't exactly one, or it has nothing to run."""

    def key(text: str) -> str:
        return text.strip("/").replace("-", "_")

    folders = targets(root)
    paths = {folder: folder.relative_to(root).as_posix() for folder in folders}
    runnable = "\n".join(f"  {paths[f]}" for f in folders if check_files(f, check))
    choices = f"These have some:\n{runnable}"
    if not name:
        raise SystemExit(f"Say which one: make {check} name=<name>. {choices}")
    matches = [f for f in folders if key(name) in (key(f.name), key(paths[f]))]
    if not matches:
        raise SystemExit(f"No client, component or workflow is called '{name}'. {choices}")
    if len(matches) > 1:
        options = " or ".join(f"name={paths[f]}" for f in matches)
        raise SystemExit(f"More than one is called '{name}'. Use {options}.")
    folder = matches[0]
    if not check_files(folder, check):
        what = "evals" if check == "evals" else "integration tests"
        why = " Clients never do." if check == "evals" and folder.parent.name == "clients" else ""
        raise SystemExit(f"{paths[folder]} has no {what}.{why} {choices}")
    return folder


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


def integration_command(folder: Path) -> list[str]:
    tests = folder / CHECKS["integration-test"][0]
    return [sys.executable, "-m", "pytest", "-v", "-m", "integration", str(tests)]


def main(check: str, name: str) -> int:
    folder = find(name, check)
    if check == "evals":
        return run_evals(folder)
    return subprocess.run(integration_command(folder), cwd=ROOT).returncode


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in CHECKS:
        raise SystemExit(f"Usage: run_checks.py <{'|'.join(CHECKS)}> <name>")
    raise SystemExit(main(*sys.argv[1:]))
