"""Decide whether a filer is the company searched for, from its name and location."""

from __future__ import annotations

import re
from typing import Literal

Confidence = Literal["high", "medium", "low"]

_SUFFIXES = {
    "inc",
    "incorporated",
    "llc",
    "ltd",
    "limited",
    "corp",
    "corporation",
    "co",
    "company",
    "lp",
    "llp",
    "plc",
    "pbc",
}
_VEHICLE_NAME = re.compile(r"\ba series of\b|\bspv\b", re.IGNORECASE)
_LOWER: dict[Confidence, Confidence] = {"high": "medium", "medium": "low", "low": "low"}


def _words(name: str) -> list[str]:
    """The name's words, without case, punctuation or trailing suffixes such as Inc."""
    words = re.sub(r"[^\w]+|_", " ", re.sub(r"[.'’]", "", name.casefold())).split()
    while len(words) > 1 and words[-1] in _SUFFIXES:
        words.pop()
    return words


def name_match(searched: str, filer: str) -> tuple[Confidence, str] | None:
    """How well the filer's name matches, or None when it isn't a match.

    A filer matches when its name is the searched name, or begins with all of it. A name that
    only mentions it elsewhere doesn't.
    """
    target = "".join(_words(searched))
    words = _words(filer)
    if "".join(words) == target:
        return "high", "Same name"
    if any("".join(words[:end]) == target for end in range(1, len(words))):
        return "medium", "The filer's name starts with the searched name but has more words"
    return None


def is_vehicle_name(filer: str) -> bool:
    """True for names that mark an investment vehicle, such as "a Series of"."""
    return bool(_VEHICLE_NAME.search(filer))


def check_location(
    match: tuple[Confidence, str],
    *,
    state: str | None,
    city: str | None,
    filed_state: str | None,
    filed_city: str | None,
) -> tuple[Confidence, str]:
    """Lower the confidence by one level if the state or city given disagrees with the filing."""
    confidence, reason = match
    differs = []
    if state and filed_state and state != filed_state.upper():
        differs.append(f"state is {filed_state}, not {state}")
    if city and filed_city and _words(city) != _words(filed_city):
        differs.append(f"city is {filed_city}, not {city.strip()}")
    if differs:
        return _LOWER[confidence], f"{reason}; {' and '.join(differs)}"
    return confidence, reason
