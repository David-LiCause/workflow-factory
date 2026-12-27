"""A client's interface, read from its code: check its shape, and generate its docs.

The interface is defined once, in the client's code: its one public class, that class's
constructor and public methods, and the models and errors it exports (see
``standards/docs/client.md``). This module:

- finds the client class (the one class in ``__all__`` that isn't a model or an error);
- checks its shape (``problems``);
- renders the README's Class section (``render``), and the full Python reference in
  ``AGENTS.md`` (``render_reference``), each between two markers.

Write every client's docs: ``uv run python standards/conformance-tests/client_interface.py``.
The conformance tests use the same functions and fail when a file is out of date.
"""

from __future__ import annotations

import importlib
import importlib.util
import inspect
import pkgutil
import typing
from pathlib import Path
from types import ModuleType
from typing import Any, TypeVar

from pydantic import BaseModel

import clients as clients_pkg

_spec = importlib.util.spec_from_file_location(
    "component_interface", Path(__file__).with_name("component_interface.py")
)
_component = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_component)
type_name = _component.type_name

START = "<!-- interface:start (generated: standards/conformance-tests/client_interface.py) -->"
END = "<!-- interface:end -->"
_MAX_LINE = 100


# --- finding and checking the client class ---------------------------------------------------


def is_model_or_error(obj: object) -> bool:
    return inspect.isclass(obj) and issubclass(obj, BaseModel | BaseException)


def client_classes(module: ModuleType) -> list[type]:
    """The classes in ``__all__`` that aren't models or errors (a conforming client has one)."""
    return [
        obj
        for name in getattr(module, "__all__", [])
        if inspect.isclass(obj := getattr(module, name, None)) and not is_model_or_error(obj)
    ]


def methods(cls: type) -> list[tuple[str, Any]]:
    """The public methods defined on ``cls``, in source order."""
    found = []
    for name, attr in vars(cls).items():
        if name.startswith("_"):
            continue
        fn = attr.__func__ if isinstance(attr, staticmethod | classmethod) else attr
        if inspect.isfunction(fn):
            found.append((name, fn))
    return found


def problems(cls: type) -> list[str]:
    """What's wrong with ``cls`` as a client; empty when it has the standard shape."""
    found: list[str] = []
    if not _own_doc(cls):
        found.append("the class needs a docstring")
    if "__init__" in vars(cls):
        found += [f"constructor: {p}" for p in _signature_problems(cls.__init__, docstring=False)]
        described = _component.arg_descriptions(cls.__init__)
        unexplained = [p.name for p in _params(cls.__init__) if p.name not in described]
        if unexplained:
            found.append(
                f"constructor: the docstring's `Args:` section must describe: {unexplained}"
            )
    public = methods(cls)
    if not public:
        found.append("needs at least one public method")
    for name, fn in public:
        found += [f"{name}(): {p}" for p in _signature_problems(fn, docstring=True)]
    return found


def _signature_problems(fn: Any, *, docstring: bool) -> list[str]:
    found = []
    if docstring and not inspect.getdoc(fn):
        found.append("needs a docstring")
    try:
        hints = typing.get_type_hints(fn)
    except NameError as exc:
        return [*found, f"type hints can't be resolved: {exc}"]
    untyped = [
        p.name
        for p in _params(fn)
        if p.name not in hints and p.kind not in (p.VAR_POSITIONAL, p.VAR_KEYWORD)
    ]
    if untyped:
        found.append(f"parameters need types: {untyped}")
    if "return" not in hints:
        found.append("needs a return type")
    return found


# --- rendering the docs ----------------------------------------------------------------------


def render(cls: type, module: ModuleType) -> str:
    """The README's Class section: how to create it, its parameters and its methods."""
    parameters = "None."
    if "__init__" in vars(cls) and (params := _params(cls.__init__)):
        hints = typing.get_type_hints(cls.__init__)
        described = _component.arg_descriptions(cls.__init__)
        rows = [
            [
                f"`{p.name}`",
                _component.plain_type(_without_none(hints[p.name], p)),
                _default(p),
                described[p.name],
            ]
            for p in params
        ]
        parameters = _component._table(["Name", "Type", "Default", "Description"], rows)
    rows = [[f"`{n}`", _summary(fn), _takes(fn), _returns(fn)] for n, fn in methods(cls)]
    table = _component._table(["Method", "What it does", "Takes", "Returns"], rows)
    return "\n".join(
        [
            "## Class",
            "",
            "```python",
            _call(cls),
            "```",
            "",
            "### Parameters",
            "",
            parameters,
            "",
            "### Methods",
            "",
            table,
        ]
    )


def _call(cls: type) -> str:
    """How to create the client, without types: ``Storage(root)``."""
    parts: list[str] = []
    for p in _params(cls.__init__) if "__init__" in vars(cls) else []:
        if p.kind is p.KEYWORD_ONLY and "*" not in parts:
            parts.append("*")
        default = "" if p.default is p.empty else f"={_component.py_repr(p.default)}"
        parts.append(f"{p.name}{default}")
    line = f"{cls.__name__}({', '.join(parts)})"
    if len(line) > _MAX_LINE:
        line = f"{cls.__name__}(\n" + "".join(f"    {p},\n" for p in parts) + ")"
    return line


def render_reference(cls: type, module: ModuleType) -> str:
    """The Reference section of ``AGENTS.md``: signatures, methods, models and errors."""
    lines = [f"class {cls.__name__}:"]
    lines.append(_def("__init__", cls.__init__) if "__init__" in vars(cls) else "    ...")
    lines += [_def(name, fn) for name, fn in methods(cls)]
    parts = ["```python", "\n".join(lines), "```", "", _own_doc(cls)]

    parts += ["", "| Method | Description |", "| --- | --- |"]
    for name, fn in methods(cls):
        parts.append(f"| `{name}()` | {_cell(' '.join(inspect.getdoc(fn).split()))} |")

    exported = [getattr(module, n) for n in module.__all__]
    for model in [m for m in exported if inspect.isclass(m) and issubclass(m, BaseModel)]:
        parts += ["", f"**`{model.__name__}`**", "", _component._fields_table(model)]
    errors = [e for e in exported if inspect.isclass(e) and issubclass(e, BaseException)]
    if errors:
        parts += ["", "| Error | Raised when |", "| --- | --- |"]
        for error in errors:
            parts.append(f"| `{error.__name__}` | {_cell(' '.join(_own_doc(error).split()))} |")
    return "\n".join(parts)


def _without_none(tp: Any, param: inspect.Parameter) -> Any:
    """``X`` for an ``X | None = None`` parameter: its default already says it's optional."""
    rest = [a for a in typing.get_args(tp) if a is not type(None)]
    optional = param.default is None and len(rest) == 1
    return rest[0] if optional and type(None) in typing.get_args(tp) else tp


def _default(param: inspect.Parameter) -> str:
    if param.default is param.empty:
        return "required"
    return "optional" if param.default is None else f"`{param.default}`"


def _summary(fn: Any) -> str:
    """The first paragraph of the docstring, on one line."""
    first = (inspect.getdoc(fn) or "").split("\n\n")[0]
    return " ".join(first.split()).replace("``", "`")


def _takes(fn: Any) -> str:
    names = [f"`{p.name}`" + ("" if p.default is p.empty else " (optional)") for p in _params(fn)]
    return ", ".join(names) or "nothing"


def _returns(fn: Any) -> str:
    hints = typing.get_type_hints(fn)
    if hints["return"] is type(None):
        return "nothing"
    text = _component.plain_type(hints["return"])
    # A generic return is an instance of a model class the caller passes: name that parameter.
    for name, tp in hints.items():
        if typing.get_origin(tp) is type and isinstance(var := typing.get_args(tp)[0], TypeVar):
            text = text.replace(f"`{var.__name__}`", f"`{name}`")
    return text


RENDER = {"README.md": render, "AGENTS.md": render_reference}


def update(file: str, text: str, cls: type, module: ModuleType) -> str:
    """``text`` of ``file`` with the part between the markers generated again."""
    start, end = text.find(START), text.find(END)
    if start == -1 or end < start:
        raise ValueError(f"{file} has no interface markers: {START} ... {END}")
    return f"{text[: start + len(START)]}\n\n{RENDER[file](cls, module)}\n\n{text[end:]}"


def write_all() -> list[Path]:
    """Update the docs of every conforming client; return the files changed."""
    changed = []
    for info in pkgutil.iter_modules(clients_pkg.__path__):
        if not info.ispkg:
            continue
        module = importlib.import_module(f"{clients_pkg.__name__}.{info.name}")
        classes = client_classes(module)
        if len(classes) != 1 or problems(classes[0]):
            continue  # not conforming yet: the conformance tests say why
        for file in RENDER:
            path = Path(clients_pkg.__path__[0]) / info.name / file
            text = path.read_text(encoding="utf-8") if path.is_file() else ""
            if START not in text:
                continue
            new = update(file, text, classes[0], module)
            if new != text:
                path.write_text(new, encoding="utf-8")
                changed.append(path)
    return changed


def _own_doc(cls: type) -> str:
    """The class's own docstring, not one inherited from a base class."""
    return inspect.cleandoc(cls.__doc__) if cls.__dict__.get("__doc__") else ""


def _params(fn: Any) -> list[inspect.Parameter]:
    """Parameters of ``fn`` without ``self`` or ``cls``."""
    params = list(inspect.signature(fn).parameters.values())
    return params[1:] if params and params[0].name in ("self", "cls") else params


def _def(name: str, fn: Any) -> str:
    """``fn`` as an indented stub line: ``def name(self, a: int) -> str: ...``."""
    hints = typing.get_type_hints(fn)
    prefix = "async def" if inspect.iscoroutinefunction(fn) else "def"
    first = list(inspect.signature(fn).parameters)[:1]
    parts = [p for p in first if p in ("self", "cls")]
    kw_only_started = False
    for p in _params(fn):
        if p.kind is p.KEYWORD_ONLY and not kw_only_started:
            parts.append("*")
            kw_only_started = True
        text = f"{p.name}: {type_name(hints[p.name])}" if p.name in hints else p.name
        if p.kind is p.VAR_POSITIONAL:
            text = f"*{text}"
            kw_only_started = True
        elif p.kind is p.VAR_KEYWORD:
            text = f"**{text}"
        if p.default is not p.empty:
            text = f"{text} = {_component.py_repr(p.default)}"
        parts.append(text)
    returns = type_name(hints["return"]) if "return" in hints else "None"
    line = f"    {prefix} {name}({', '.join(parts)}) -> {returns}: ..."
    if len(line) > _MAX_LINE:
        inner = "".join(f"        {p},\n" for p in parts)
        line = f"    {prefix} {name}(\n{inner}    ) -> {returns}: ..."
    return line


def _cell(text: str) -> str:
    """Escape pipes so a value like ``Path | None`` stays in its table cell."""
    return text.replace("|", "\\|")


if __name__ == "__main__":
    for path in write_all():
        print(f"Updated {path}")
