"""A component's interface, read from its code: check its shape, and generate its README section.

The interface is defined once, in the component's code: its one public function and that
function's input and output models (see ``standards/docs/component.md``). This module:

- finds the entry point (the one function in ``__all__``) and checks its shape (``problems``);
- renders the README's Inputs and Outputs sections from it (``render``), between two markers.

Write every component README: ``uv run python standards/conformance-tests/component_interface.py``.
The conformance tests use the same functions and fail when a README is out of date.
"""

from __future__ import annotations

import importlib
import inspect
import pkgutil
import re
import types
import typing
from datetime import date, datetime
from os import PathLike
from pathlib import Path
from types import ModuleType
from typing import Annotated, Any, Literal, TypeVar, Union, get_args, get_origin

import annotated_types
from pydantic import BaseModel
from pydantic.fields import FieldInfo

import components as components_pkg
from components.metrics import Metrics, Result

START = "<!-- interface:start (generated: standards/conformance-tests/component_interface.py) -->"
END = "<!-- interface:end -->"


# --- finding and checking the entry point ----------------------------------------------------


def entry_points(module: ModuleType) -> list[Any]:
    """The functions the component exports in ``__all__`` (a conforming one has exactly one)."""
    return [
        obj
        for name in getattr(module, "__all__", [])
        if inspect.isfunction(obj := getattr(module, name, None))
    ]


def input_model(fn: Any) -> type[BaseModel] | None:
    """The type of the first parameter, if it is a Pydantic model."""
    params = list(inspect.signature(fn).parameters.values())
    tp = typing.get_type_hints(fn).get(params[0].name) if params else None
    return tp if _is_model(tp) else None


def output_model(fn: Any) -> type[BaseModel] | None:
    """X for a return type of ``Result[X]``, if X is a Pydantic model."""
    meta = getattr(typing.get_type_hints(fn).get("return"), "__pydantic_generic_metadata__", None)
    if not meta or meta["origin"] is not Result or len(meta["args"]) != 1:
        return None
    tp = meta["args"][0]
    return tp if _is_model(tp) else None


def problems(fn: Any) -> list[str]:
    """What's wrong with ``fn`` as an entry point; empty when it has the standard shape."""
    found: list[str] = []
    if inspect.iscoroutinefunction(fn):
        found.append("must be a sync function")
    if not inspect.getdoc(fn):
        found.append("needs a docstring")
    try:
        hints = typing.get_type_hints(fn)
    except NameError as exc:
        return [*found, f"type hints can't be resolved: {exc}"]

    params = list(inspect.signature(fn).parameters.values())
    positional = (inspect.Parameter.POSITIONAL_ONLY, inspect.Parameter.POSITIONAL_OR_KEYWORD)
    if not params or params[0].kind not in positional or input_model(fn) is None:
        found.append("the first parameter must be the input, typed as a Pydantic model")
    rest = params[1:]
    not_keyword_only = [p.name for p in rest if p.kind is not inspect.Parameter.KEYWORD_ONLY]
    if not_keyword_only:
        found.append(f"parameters after the input must be keyword-only: {not_keyword_only}")
    untyped = [p.name for p in rest if p.name not in hints]
    if untyped:
        found.append(f"keyword-only parameters need types: {untyped}")
    described = arg_descriptions(fn)
    unexplained = [p.name for p in rest if p.name not in described]
    if unexplained:
        found.append(f"the docstring's `Args:` section must describe: {', '.join(unexplained)}")
    if output_model(fn) is None:
        found.append("must return Result[<Output model>] from components.metrics")

    for role, model in (("input", input_model(fn)), ("output", output_model(fn))):
        if model is None:
            continue
        undescribed = [
            name
            for name, info in model.model_fields.items()
            if not (info.description and info.description.strip())
        ]
        if undescribed:
            found.append(f"{role} model fields need a description: {', '.join(undescribed)}")
        try:
            model.model_json_schema()
        except Exception as exc:  # noqa: BLE001 - any failure means it isn't plain data
            reason = str(exc).splitlines()[0]
            found.append(
                f"{role} model {model.__name__} must be plain data with a JSON schema; pass "
                f"clients and other objects as keyword-only parameters ({reason})"
            )
    return found


# --- rendering the README section ------------------------------------------------------------


def render(fn: Any) -> str:
    """The Inputs and Outputs sections for ``fn``: tables of fields, with types in plain words."""
    params = list(inspect.signature(fn).parameters.values())[1:]
    hints, described = typing.get_type_hints(fn), arg_descriptions(fn)
    inputs = [_input_row(name, info) for name, info in input_model(fn).model_fields.items()]
    inputs += [
        [
            f"`{p.name}`",
            plain_type(hints[p.name]),
            "required" if p.default is inspect.Parameter.empty else "optional",
            described[p.name],
        ]
        for p in params
    ]
    return "\n".join(
        [
            "## Inputs",
            "",
            _table(["Field", "Type", "Default", "Description"], inputs),
            "",
            "## Outputs",
            "",
            _output_table(output_model(fn)),
            "",
            "### Metrics",
            "",
            _output_table(Metrics),
        ]
    )


def arg_descriptions(fn: Any) -> dict[str, str]:
    """The ``Args:`` section of a Google-style docstring: parameter name -> description."""
    found: dict[str, str] = {}
    name, inside = None, False
    for line in (inspect.getdoc(fn) or "").splitlines():
        if line.strip() == "Args:":
            inside = True
        elif inside and line.strip() and not line.startswith(" "):
            break
        elif inside and (match := re.match(r" {4}(\w+): (.+)", line)):
            name = match[1]
            found[name] = match[2].strip()
        elif inside and name and line.strip():
            found[name] += f" {line.strip()}"
    return found


_PLAIN = {str: "text", bool: "true/false", int: "number", float: "number", bytes: "bytes"}
_PLAIN |= {Any: "any object", Path: "file path", date: "date", datetime: "date and time"}


def plain_type(tp: Any) -> str:
    """A type in plain words: ``text or none``, ``list of text``. Models keep their name."""
    if tp in _PLAIN:
        return _PLAIN[tp]
    if tp is type(None):
        return "none"
    origin, args = get_origin(tp), get_args(tp)
    if origin is Annotated:
        return plain_type(args[0])
    if origin in (Union, types.UnionType):
        return " or ".join(plain_type(a) for a in args)
    if origin is Literal:
        return "one of " + ", ".join(f"`{a}`" for a in args)
    if origin is list:
        if get_origin(args[0]) is Literal:
            return "any of " + ", ".join(f"`{a}`" for a in get_args(args[0]))
        return f"list of {plain_type(args[0])}"
    if origin is dict and args == (str, int):
        return "count per service"
    if origin is PathLike:
        return "path"
    if origin is type:
        return "a Pydantic model class"
    return f"`{type_name(tp)}`"


def _input_row(name: str, info: FieldInfo) -> list[str]:
    default = None if info.is_required() else info.get_default(call_default_factory=True)
    if info.is_required():
        need = "required"
    elif default is None or default == "" or default == []:
        need = "optional"
    elif isinstance(default, list):
        need = ", ".join(f"`{v}`" for v in default)
    else:
        need = f"`{default}`"
    # "optional" already says that None is allowed.
    args = [a for a in get_args(info.annotation) if a is not type(None)]
    optional = type(None) in get_args(info.annotation) and len(args) == 1
    kind = plain_type(args[0] if optional else info.annotation)
    return [f"`{name}`", kind, need, _one_line(info.description)]


def _output_table(model: type[BaseModel]) -> str:
    rows = [
        [f"`{name}`", plain_type(info.annotation), _one_line(info.description)]
        for name, info in model.model_fields.items()
    ]
    return _table(["Field", "Type", "Description"], rows)


def _table(head: list[str], rows: list[list[str]]) -> str:
    lines = [head, ["---"] * len(head), *([_cell(c) for c in row] for row in rows)]
    return "\n".join(f"| {' | '.join(line)} |" for line in lines)


def _one_line(text: str | None) -> str:
    return " ".join((text or "").split())


def update(readme: str, fn: Any) -> str:
    """``readme`` with the text between the markers replaced by ``render(fn)``."""
    start, end = readme.find(START), readme.find(END)
    if start == -1 or end < start:
        raise ValueError(f"README has no interface markers: {START} ... {END}")
    return f"{readme[: start + len(START)]}\n\n{render(fn)}\n\n{readme[end:]}"


def type_name(tp: Any) -> str:
    """A type as you would write it: ``Path | None``, ``list[ExtractedRow[T]]``."""
    if tp is type(None):
        return "None"
    if tp is Any:
        return "Any"
    if isinstance(tp, TypeVar):
        return tp.__name__
    origin, args = get_origin(tp), get_args(tp)
    if origin is Annotated:
        return type_name(args[0])
    if origin in (Union, types.UnionType):
        return " | ".join(type_name(a) for a in args)
    if origin is Literal:
        return f"Literal[{', '.join(repr(a) for a in args)}]"
    if origin is not None:
        name = getattr(origin, "__name__", str(origin))
        return f"{name}[{', '.join(type_name(a) for a in args)}]" if args else name
    meta = getattr(tp, "__pydantic_generic_metadata__", None)
    if meta and meta["origin"] is not None:
        return f"{meta['origin'].__name__}[{', '.join(type_name(a) for a in meta['args'])}]"
    if isinstance(tp, type):
        return tp.__name__
    return str(tp).replace("typing.", "")


def write_all() -> list[Path]:
    """Update the README of every conforming component; return the READMEs changed."""
    changed = []
    for info in pkgutil.iter_modules(components_pkg.__path__):
        if not info.ispkg:
            continue
        functions = entry_points(importlib.import_module(f"{components_pkg.__name__}.{info.name}"))
        readme = Path(components_pkg.__path__[0]) / info.name / "README.md"
        if len(functions) != 1 or problems(functions[0]) or not readme.is_file():
            continue  # not conforming yet: the conformance tests say why
        text = readme.read_text(encoding="utf-8")
        if START not in text:
            continue
        new = update(text, functions[0])
        if new != text:
            readme.write_text(new, encoding="utf-8")
            changed.append(readme)
    return changed


def _is_model(tp: object) -> bool:
    return isinstance(tp, type) and issubclass(tp, BaseModel)


def py_repr(value: Any) -> str:
    """``repr`` with strings in double quotes, as ruff formats Python code."""
    if isinstance(value, str) and '"' not in value:
        return '"' + repr(value)[1:-1].replace("\\'", "'") + '"'
    return repr(value)


def _fields_table(model: type[BaseModel] | None) -> str:
    if model is None:
        return ""
    rows = ["| Field | Type | Default | Description |", "| --- | --- | --- | --- |"]
    for name, info in model.model_fields.items():
        kind = f"`{type_name(info.annotation)}`{_constraints(info)}"
        description = " ".join((info.description or "").split())
        cells = [f"`{name}`", kind, _default(info), description]
        rows.append("| " + " | ".join(_cell(c) for c in cells) + " |")
    return "\n".join(rows)


def _default(info: FieldInfo) -> str:
    if info.is_required():
        return "required"
    if info.default_factory is not None:
        return f"`{getattr(info.default_factory, '__name__', 'factory')}()`"
    return f"`{info.default!r}`"


_BOUNDS = {
    annotated_types.Ge: ("ge", ">="),
    annotated_types.Gt: ("gt", ">"),
    annotated_types.Le: ("le", "<="),
    annotated_types.Lt: ("lt", "<"),
    annotated_types.MinLen: ("min_length", "min length"),
    annotated_types.MaxLen: ("max_length", "max length"),
}


def _constraints(info: FieldInfo) -> str:
    found = [
        f"{label} {getattr(item, attr)}"
        for item in info.metadata
        for kind, (attr, label) in _BOUNDS.items()
        if isinstance(item, kind)
    ]
    return f" ({', '.join(found)})" if found else ""


def _cell(text: str) -> str:
    """Escape pipes so a value like ``Path | None`` stays in its table cell."""
    return text.replace("|", "\\|")


if __name__ == "__main__":
    for path in write_all():
        print(f"Updated {path}")
