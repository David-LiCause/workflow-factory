"""Run a whole workflow once with its default settings, and save its time and cost:
``make run-workflow name=irl-events-digest``. It calls real, paid services, so nothing runs it
automatically.

It uses temporary storage and a temporary database, and sends no email. Starting empty also means
nothing is cached, so the cost is that of a first run. Saves the time and cost to a local SQLite
file, or to Supabase from GitHub Actions.
"""

from __future__ import annotations

import importlib
import json
import os
import sys
import tempfile
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

from utils.folders import ROOT
from utils.metrics.store import WRITE_URL_VAR, open_store, record_run, save_measurements


def graphs(root: Path = ROOT) -> dict[str, list[str]]:
    """Each workflow folder and its graphs in ``langgraph.json``, as ``package.module:name``."""
    config = json.loads((root / "langgraph.json").read_text(encoding="utf-8"))
    found: dict[str, list[str]] = {}
    for dependency in config["dependencies"]:
        folder = Path(dependency).as_posix()
        for target in config["graphs"].values():
            if (root / folder / "src" / target.split(".")[0]).is_dir():
                found.setdefault(folder, []).append(target)
    return found


def find_workflow(name: str) -> str:
    """The folder called ``name``, with or without ``workflows/``. Exits if there isn't one."""
    wanted = name.strip("/").replace("_", "-").removeprefix("workflows/")
    folders = graphs()
    for folder in folders:
        if folder.removeprefix("workflows/") == wanted:
            return folder
    choices = "\n".join(f"  {folder}" for folder in folders)
    raise SystemExit(f"Say which one: make run-workflow name=<name>. These can run:\n{choices}")


def invoke(target: str, tmp: str) -> dict[str, Any]:
    """Run one graph with its default settings, except for where it saves and the email."""
    module, attr = target.split(":")
    context_class = importlib.import_module(f"{module.split('.')[0]}.context").Context
    settings: dict[str, Any] = {
        "storage_root": f"{tmp}/storage",
        "database_url": f"sqlite:///{tmp}/run.db",
        "send_email": False,
    }
    # Stop if a workflow names these differently: it would then save to its real data.
    if missing := {"storage_root", "database_url"} - set(context_class.model_fields):
        raise ValueError(f"{context_class.__module__} has no {', '.join(sorted(missing))}")
    settings = {k: v for k, v in settings.items() if k in context_class.model_fields}
    graph = getattr(importlib.import_module(module), attr)
    return graph.invoke({}, context=context_class(**settings))


def main(name: str) -> int:
    folder = find_workflow(name)
    db = open_store()
    load_dotenv(ROOT / ".env")
    os.environ.pop(WRITE_URL_VAR, None)  # the workflow doesn't need the metrics database login
    try:
        with (
            tempfile.TemporaryDirectory() as tmp,
            record_run(db, type="workflow_run", target=folder) as run,
        ):
            states = [invoke(target, tmp) for target in graphs()[folder]]
            errors = [str(error) for state in states for error in state.get("errors", [])]
            run.cost_usd = sum(m.cost_usd for state in states for m in state.get("metrics", []))
            values = {"cost_usd": run.cost_usd, "errors": len(errors)}
            save_measurements(db, run, folder, values)
    finally:
        db.close()
    for error in errors:
        print(f"Error: {error}")
    print(f"{folder}: {run.duration_seconds:.0f} s, ${run.cost_usd:.4f}, {len(errors)} errors")
    print("Saved the results.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(" ".join(sys.argv[1:]).strip()))
