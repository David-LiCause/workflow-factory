"""A workflow project's interface, read from its code: check its shape, and generate the parts of
its docs that come from code.

The interface is defined once, in the project's code (see ``standards/docs/workflow.md``):

- inputs: ``Context`` in ``<package>/context.py``;
- per workflow: ``graph`` and ``TABLES`` (table name -> row model) in ``<workflow>/graph.py``.

This module checks their shape (``context_problems``, ``workflow_problems``) and writes two blocks
from them, each between two markers:

- the graph diagram in ``README.md`` (``render_graphs``);
- the settings and output tables in ``AGENTS.md`` (``render_reference``).

Write every workflow's: ``uv run python standards/conformance-tests/workflow_interface.py``.
The conformance tests use the same functions and fail when a block is out of date.

To check another repo's workflows (one that includes this repo as a submodule), set
``WORKFLOW_ROOT`` to that repo's root, the folder holding its ``workflows/`` and
``langgraph.json``. Left unset, it is this repo.
"""

from __future__ import annotations

import importlib
import importlib.util
import inspect
import json
import operator
import os
import typing
from pathlib import Path
from types import ModuleType
from typing import Any

from pydantic import BaseModel, TypeAdapter
from pydantic.fields import FieldInfo

from components.metrics import Metrics

_spec = importlib.util.spec_from_file_location(
    "component_interface", Path(__file__).with_name("component_interface.py")
)
_component = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_component)
type_name = _component.type_name

# STANDARDS_ROOT is this repo, which holds the standards and templates. ROOT is the repo whose
# workflows are checked: this one, unless WORKFLOW_ROOT names another.
STANDARDS_ROOT = Path(__file__).resolve().parents[2]


def workflow_root(value: str | None = None) -> Path:
    """The repo whose workflows are checked: ``value`` (``WORKFLOW_ROOT`` by default), or this
    repo when it's unset. Fails when the folder has no ``workflows/`` or ``langgraph.json``."""
    value = os.environ.get("WORKFLOW_ROOT") if value is None else value
    if not value:
        return STANDARDS_ROOT
    root = Path(value).expanduser().resolve()
    missing = [n for n in ("workflows", "langgraph.json") if not (root / n).exists()]
    if missing:
        raise FileNotFoundError(f"WORKFLOW_ROOT={value}: {root} has no {' or '.join(missing)}")
    return root


ROOT = workflow_root()
WORKFLOWS_DIR = ROOT / "workflows"
_GENERATED = "(generated: standards/conformance-tests/workflow_interface.py)"
# Each generated block, by the file it's in: its start and end markers.
MARKERS = {
    "README.md": (f"<!-- graph:start {_GENERATED} -->", "<!-- graph:end -->"),
    "AGENTS.md": (f"<!-- interface:start {_GENERATED} -->", "<!-- interface:end -->"),
}

# State fields every workflow has, with the type and reducer each must use.
REQUIRED_STATE = {"errors": list[str], "metrics": list[Metrics]}


# --- finding a project's parts ---------------------------------------------------------------


def projects() -> list[str]:
    """Project folders under ``workflows/`` (each has a ``pyproject.toml``)."""
    return sorted(p.name for p in WORKFLOWS_DIR.iterdir() if (p / "pyproject.toml").is_file())


def package_of(project: str) -> str:
    return project.replace("-", "_")


def package_dir(project: str) -> Path:
    return WORKFLOWS_DIR / project / "src" / package_of(project)


def workflow_names(project: str) -> list[str]:
    """The project's workflows: folders in its package that hold a ``graph.py``."""
    folder = package_dir(project)
    if not folder.is_dir():
        return []
    return sorted(p.name for p in folder.iterdir() if (p / "graph.py").is_file())


def graph_module(project: str, workflow: str) -> ModuleType:
    return importlib.import_module(f"{package_of(project)}.{workflow}.graph")


def node_names(project: str) -> set[str]:
    """Every node in the project's graphs, without LangGraph's own start and end."""
    return {
        node
        for workflow in workflow_names(project)
        for node in graph_module(project, workflow).graph.builder.nodes
    }


def context_class(project: str) -> Any:
    return getattr(importlib.import_module(f"{package_of(project)}.context"), "Context", None)


def langgraph_config() -> dict[str, Any]:
    return json.loads((ROOT / "langgraph.json").read_text(encoding="utf-8"))


# --- checking --------------------------------------------------------------------------------


def context_problems(cls: Any) -> list[str]:
    """What's wrong with ``Context``; empty when it has the standard shape."""
    if not (inspect.isclass(cls) and issubclass(cls, BaseModel)):
        return ["context.py must define `Context`, a Pydantic model"]
    found = []
    missing = [f for f in ("storage_root", "database_url") if f not in cls.model_fields]
    if missing:
        found.append(f"Context needs the fields: {', '.join(missing)}")
    undescribed = [n for n, info in cls.model_fields.items() if not _described(info)]
    if undescribed:
        found.append(f"Context fields need a description: {', '.join(undescribed)}")
    try:
        cls.model_json_schema()
    except Exception as exc:  # noqa: BLE001 - any failure means it isn't plain settings
        found.append(
            "Context must hold plain, JSON-serializable settings; build clients from them as "
            f"cached properties ({str(exc).splitlines()[0]})"
        )
    return found


def workflow_problems(module: ModuleType, context: Any) -> list[str]:
    """What's wrong with a workflow's ``graph.py``; empty when it has the standard shape."""
    found: list[str] = []
    graph = getattr(module, "graph", None)
    builder = getattr(graph, "builder", None)
    if builder is None or not hasattr(graph, "get_graph"):
        return ["graph.py must export `graph`, the compiled graph"]
    if builder.context_schema is not context:
        found.append("build the graph with StateGraph(..., context_schema=Context)")
    found += state_problems(builder.state_schema)

    tables = getattr(module, "TABLES", None)
    if not isinstance(tables, dict) or not tables:
        return [*found, "graph.py must define TABLES: {table name: row model}, for every table"]
    for name, model in tables.items():
        if not (isinstance(name, str) and inspect.isclass(model) and issubclass(model, BaseModel)):
            found.append(f"TABLES[{name!r}] must map a table name to a Pydantic row model")
            continue
        if "Key:" not in _own_doc(model):
            found.append(f"{model.__name__} needs a docstring naming its key (`Key: ...`)")
        undescribed = [n for n, info in model.model_fields.items() if not _described(info)]
        if undescribed:
            found.append(f"{model.__name__} fields need a description: {', '.join(undescribed)}")
    return found


def state_problems(state: Any) -> list[str]:
    """What's wrong with the state schema: required fields, and plain data only."""
    found = []
    try:
        hints = typing.get_type_hints(state, include_extras=True)
    except Exception as exc:  # noqa: BLE001
        return [f"state type hints can't be resolved: {exc}"]
    for field, tp in REQUIRED_STATE.items():
        args = typing.get_args(hints.get(field))
        if not (len(args) == 2 and args[0] == tp and args[1] is operator.add):
            found.append(f"state needs `{field}: Annotated[{type_name(tp)}, operator.add]`")
    try:
        TypeAdapter(state).json_schema()
    except Exception as exc:  # noqa: BLE001 - any failure means it isn't plain data
        found.append(
            "state must hold plain data only; clients belong on Context "
            f"({str(exc).splitlines()[0]})"
        )
    return found


# --- rendering the generated blocks ----------------------------------------------------------


def render_graphs(project: str) -> str:
    """README.md: each workflow's graph, with a heading when there is more than one."""
    names = workflow_names(project)
    parts = []
    for workflow in names:
        mermaid = graph_module(project, workflow).graph.get_graph().draw_mermaid().strip()
        heading = f"### `{workflow}`\n\n" if len(names) > 1 else ""
        parts.append(f"{heading}```mermaid\n{mermaid}\n```")
    return "\n\n".join(parts)


def render_reference(project: str) -> str:
    """AGENTS.md: every setting, then every table each workflow writes."""
    parts = [
        "### Settings",
        "",
        "`Context` (`context.py`): settings for a run. Fields left out use their defaults.",
        "",
        _context_table(context_class(project)),
    ]
    for workflow in workflow_names(project):
        parts += ["", f"### `{workflow}` tables"]
        for name, model in graph_module(project, workflow).TABLES.items():
            doc = " ".join(_own_doc(model).split())
            parts += ["", f"**`{name}`** (`{model.__name__}`): {doc}", ""]
            parts.append(_component._fields_table(model))
    return "\n".join(parts)


RENDER = {"README.md": render_graphs, "AGENTS.md": render_reference}


def has_markers(text: str, file: str) -> bool:
    start, end = (text.find(marker) for marker in MARKERS[file])
    return -1 < start < end


def update(text: str, project: str, file: str) -> str:
    """``text``, the project's ``file``, with its generated block brought up to date."""
    start, end = MARKERS[file]
    if not has_markers(text, file):
        raise ValueError(f"{file} has no markers: {start} ... {end}")
    before = text[: text.find(start) + len(start)]
    return f"{before}\n\n{RENDER[file](project)}\n\n{text[text.find(end) :]}"


def conforms(project: str) -> bool:
    """True if the project's Context and every workflow have the standard shape."""
    names = workflow_names(project)
    try:
        context = context_class(project)
        if not names or context_problems(context):
            return False
        return not any(workflow_problems(graph_module(project, w), context) for w in names)
    except Exception:  # noqa: BLE001 - an import error: the conformance tests say why
        return False


def write_all() -> list[Path]:
    """Update the generated blocks of every conforming project; return the files changed."""
    changed = []
    for project in projects():
        if not conforms(project):
            continue
        for file in MARKERS:
            path = WORKFLOWS_DIR / project / file
            text = path.read_text(encoding="utf-8") if path.is_file() else ""
            if not has_markers(text, file):
                continue
            new = update(text, project, file)
            if new != text:
                path.write_text(new, encoding="utf-8")
                changed.append(path)
    return changed


def _context_table(model: type[BaseModel]) -> str:
    """Like the component fields table, but computed defaults (env vars, today) aren't
    evaluated, so the docs don't change with the machine or the day."""
    rows = ["| Field | Type | Default | Description |", "| --- | --- | --- | --- |"]
    for name, info in model.model_fields.items():
        if info.default_factory is not None:
            default = "computed"
        elif info.is_required():
            default = "required"
        else:
            default = f"`{info.default!r}`"
        description = " ".join((info.description or "").split())
        cells = [f"`{name}`", f"`{type_name(info.annotation)}`", default, description]
        rows.append("| " + " | ".join(c.replace("|", "\\|") for c in cells) + " |")
    return "\n".join(rows)


def _described(info: FieldInfo) -> bool:
    return bool(info.description and info.description.strip())


def _own_doc(cls: type) -> str:
    return inspect.cleandoc(cls.__doc__) if cls.__dict__.get("__doc__") else ""


if __name__ == "__main__":
    for path in write_all():
        print(f"Updated {path}")
