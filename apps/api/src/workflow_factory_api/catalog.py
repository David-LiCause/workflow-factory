"""Read the catalog of a package: `components` or `clients`.

Each entry (one component or client) is a subpackage. Its summary comes from its `README.md`, its
extra from `README.md` or `AGENTS.md`, its rules from `SPEC.md`, and its signatures from the names
it exports (`__all__`), read with `inspect`.
"""

import importlib
import inspect
import logging
import pkgutil
import re
from pathlib import Path
from types import ModuleType
from typing import ForwardRef

from workflow_factory_api.contracts.catalog import CatalogDetail, CatalogSummary, Signature

log = logging.getLogger(__name__)

_EXTRA = re.compile(r"uv sync --extra (\w+)")
_HEADER = re.compile(r"\A---\n.*?\n---\n", re.DOTALL)


def entry_names(package: ModuleType) -> list[str]:
    """Subpackages of `package`, sorted."""
    return sorted(m.name for m in pkgutil.iter_modules(package.__path__) if m.ispkg)


def list_entries(package: ModuleType) -> list[CatalogSummary]:
    return [_summary(package, name) for name in entry_names(package)]


def get_entry(package: ModuleType, name: str) -> CatalogDetail | None:
    """The entry's detail, or None if `package` has no entry with that name."""
    if name not in entry_names(package):
        return None
    readme = without_header(_read(package, name, "README.md"))
    return CatalogDetail(
        **_summary(package, name).model_dump(),
        readme=readme,
        spec=_read(package, name, "SPEC.md"),
        signatures=signatures(package, name),
    )


def signatures(package: ModuleType, name: str) -> list[Signature]:
    """Public signatures: exported functions, and exported classes with their public methods.

    Exceptions are skipped. An entry whose dependencies (its extra) aren't installed can't be
    imported, so it has no signatures.
    """
    try:
        module = importlib.import_module(f"{package.__name__}.{name}")
    except ImportError as exc:
        log.warning("Can't import %s.%s: %s", package.__name__, name, exc)
        return []
    result: list[Signature] = []
    for export in getattr(module, "__all__", []):
        obj = getattr(module, export)
        if inspect.isclass(obj):
            if issubclass(obj, BaseException):
                continue
            result.append(_signature(export, obj, _own_doc(obj)))
            for attr, member in vars(obj).items():
                if not attr.startswith("_") and inspect.isfunction(member):
                    result.append(
                        _signature(f"{export}.{attr}", member, member.__doc__, method=True)
                    )
        elif inspect.isfunction(obj):
            result.append(_signature(export, obj, obj.__doc__))
    return result


def without_header(readme: str) -> str:
    """The README without its leading `---` header block, if it has one."""
    return _HEADER.sub("", readme, count=1).lstrip()


def summary_line(readme: str) -> str:
    """First sentence of the README's first paragraph after its title (and its `---` header)."""
    readme = without_header(readme)
    for block in re.split(r"\n\s*\n", readme):
        text = " ".join(line.strip() for line in block.splitlines())
        if text and not text.startswith("#"):
            match = re.match(r"(.+?\.)(\s|$)", text)
            return match.group(1) if match else text
    return ""


def extra_name(readme: str) -> str | None:
    """The optional extra the docs say to install (`uv sync --extra <name>`)."""
    match = _EXTRA.search(readme)
    return match.group(1) if match else None


def _summary(package: ModuleType, name: str) -> CatalogSummary:
    readme = _read(package, name, "README.md")
    # Components list their dependencies in AGENTS.md, clients in README.md.
    extra = extra_name(readme) or extra_name(_read(package, name, "AGENTS.md"))
    return CatalogSummary(name=name, summary=summary_line(readme), extra=extra)


def _read(package: ModuleType, name: str, filename: str) -> str:
    """A file from the entry's folder, or "" if it doesn't exist."""
    for root in package.__path__:
        path = Path(root) / name / filename
        if path.is_file():
            return path.read_text(encoding="utf-8")
    return ""


def _own_doc(cls: type) -> str | None:
    """The class's own docstring: not one inherited from a base class (e.g. Pydantic's), and not
    the `Name(field, ...)` one that dataclasses and NamedTuples generate."""
    doc = cls.__dict__.get("__doc__")
    return None if doc and doc.startswith(f"{cls.__name__}(") else doc


class _Raw(str):
    """An annotation written as text; printed as-is instead of quoted."""

    def __repr__(self) -> str:
        return str(self)


def _plain(annotation: object) -> object:
    """String and forward-ref annotations (`from __future__ import annotations`) as bare text."""
    if isinstance(annotation, str):
        return _Raw(annotation)
    if isinstance(annotation, ForwardRef):
        return _Raw(annotation.__forward_arg__)
    return annotation


def _signature(name: str, obj: object, doc: str | None, *, method: bool = False) -> Signature:
    if inspect.isclass(obj) and getattr(obj, "_is_protocol", False):
        text = "Protocol"
    else:
        try:
            sig = inspect.signature(obj)
        except (TypeError, ValueError):
            text = "(...)"
        else:
            params = [p.replace(annotation=_plain(p.annotation)) for p in sig.parameters.values()]
            if method and params and params[0].name in ("self", "cls"):
                params = params[1:]
            sig = sig.replace(parameters=params, return_annotation=_plain(sig.return_annotation))
            text = str(sig)
            if inspect.iscoroutinefunction(obj):
                text = f"async {text}"
    return Signature(name=name, signature=text, doc=inspect.cleandoc(doc) if doc else "")
