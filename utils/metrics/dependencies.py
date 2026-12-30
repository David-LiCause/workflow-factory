"""Which clients and components a workflow is built from, read from the imports in its code."""

from __future__ import annotations

import ast
from pathlib import Path

SHARED = ("clients", "components")
NOT_CODE = {"tests", "evals"}


def used_by(root: Path, folder: str) -> list[str]:
    """The folders ``folder`` uses, such as ``clients/llm``, including those used by the components
    it uses. ``folder`` itself is left out."""
    found: set[str] = set()
    to_read = [folder]
    while to_read:
        new = _imported(root, to_read.pop()) - found - {folder}
        found |= new
        to_read += new
    return sorted(found)


def _imported(root: Path, folder: str) -> set[str]:
    base = root / folder
    names: set[str] = set()
    for file in base.rglob("*.py"):
        if NOT_CODE & set(file.relative_to(base).parts):
            continue
        for node in ast.walk(ast.parse(file.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Import):
                names |= {alias.name for alias in node.names}
            elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
                names |= {f"{node.module}.{alias.name}" for alias in node.names}
    paths = {"/".join(n.split(".")[:2]) for n in names if n.split(".")[0] in SHARED}
    # Only clients and components have a README, not shared modules such as components/metrics.py.
    return {path for path in paths if (root / path / "README.md").is_file()}
