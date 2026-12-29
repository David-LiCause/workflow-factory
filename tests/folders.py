"""Find the client, component and workflow folders, and the checks each one has."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KINDS = ("clients", "components", "workflows")
CHECKS = {
    "evals": ("evals", "eval_*.py"),
    "integration-test": ("tests/integration", "test_*.py"),
    "coverage": ("tests", "**/test_*.py"),
}
LABELS = {"evals": "evals", "integration-test": "integration tests", "coverage": "tests"}


def check_files(folder: Path, check: str) -> list[Path]:
    """The folder's eval or integration test files; empty if it has none."""
    subfolder, pattern = CHECKS[check]
    return sorted((folder / subfolder).glob(pattern))


def targets(root: Path = ROOT) -> list[Path]:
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
        why = " Clients never do." if check == "evals" and folder.parent.name == "clients" else ""
        raise SystemExit(f"{paths[folder]} has no {LABELS[check]}.{why} {choices}")
    return folder
