"""How the evals score one article. Plain functions, so unit tests can check them for free.

Matching: a returned row matches an expected row when their names (``MATCH_ON``) are the same
after ``name_key``. Each expected row matches at most one returned row, so a duplicate is extra.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Sequence
from datetime import date
from typing import Any

from pydantic import BaseModel

Row = dict[str, Any]
Pair = tuple[Row, BaseModel]  # an expected row and the returned row that matches it

_OTHER_NAME = re.compile(r"\(.*?\)|\b(doing business as|d/b/a|dba)\b.*", re.IGNORECASE)
_LEGAL_ENDINGS = {"inc", "llc", "ltd", "corp", "corporation", "co", "company", "pa"}


def name_key(name: str) -> str:
    """A name without case, accents, punctuation, spaces, a leading "the", legal endings such as
    "Inc.", or a second name in brackets or after "doing business as"."""
    text = _OTHER_NAME.sub("", name).replace("&", " and ")
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    words = re.sub(r"[^a-z0-9]+", " ", re.sub(r"[.']", "", text)).split()
    if words[:1] == ["the"]:
        words = words[1:]
    while len(words) > 1 and words[-1] in _LEGAL_ENDINGS:
        words.pop()
    return "".join(words)


def same(expected: Any, actual: Any) -> bool:
    """Whether a detail is right. Null only equals null, dates must be the same day, and amounts
    the same to the nearest dollar. Text is compared as names; a tuple accepts any of its names."""
    if expected is None or actual is None:
        return expected is actual
    if isinstance(expected, date):
        return expected == actual
    if isinstance(expected, (int, float)):
        return round(expected) == round(actual)
    accepted = expected if isinstance(expected, tuple) else (expected,)
    return name_key(actual) in {name_key(name) for name in accepted}


def match_rows(expected: Sequence[Row], returned: Sequence[BaseModel], on: str) -> list[Pair]:
    """Each expected row that was found, with the first unused returned row of the same name."""
    unused = list(returned)
    pairs = []
    for row in expected:
        found = next((r for r in unused if same(row[on], getattr(r, on))), None)
        if found is not None:
            unused.remove(found)
            pairs.append((row, found))
    return pairs


def rows_found(expected: Sequence[Row], returned: Sequence[BaseModel], on: str) -> float | None:
    """Share of the expected rows that were found. None if the article has no rows."""
    if not expected:
        return None
    return len(match_rows(expected, returned, on)) / len(expected)


def no_extra_rows(expected: Sequence[Row], returned: Sequence[BaseModel], on: str) -> float:
    """Share of the returned rows that are expected. 1 if nothing was returned."""
    if not returned:
        return 1.0
    return len(match_rows(expected, returned, on)) / len(returned)


def details_correct(
    expected: Sequence[Row], returned: Sequence[BaseModel], on: str
) -> float | None:
    """Share of the details that are right, over the rows that were found. The name used for
    matching isn't counted. None if no rows were found."""
    checks = [
        same(value, getattr(found, field))
        for row, found in match_rows(expected, returned, on)
        for field, value in row.items()
        if field != on
    ]
    return sum(checks) / len(checks) if checks else None
