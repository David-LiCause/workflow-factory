"""Decide whether an applicant is the company searched for, from its name and location."""

from __future__ import annotations

import re
from typing import Literal

Confidence = Literal["high", "medium", "low"]

_SUFFIXES = set(
    "inc incorporated llc ltd limited corp corporation co company lp llp plc pbc pte pty "
    "gmbh ag ab sa sas srl sro spa bv nv oy as aps kk".split()
)
# Words that may follow a company's own name without making it another company.
_DESCRIPTORS = set(
    "ai bio biomedical devices device diagnostics digital health healthcare imaging labs "
    "laboratories medical medtech sciences software systems technologies technology "
    "therapeutics usa".split()
)
_DBA = re.compile(r"\b(?:d/b/a|dba)\b", re.IGNORECASE)
# Dotted letters, such as L.L.C. and S.R.O., are one word.
_DOTTED = re.compile(r"\b(?:[^\W\d_]\.){2,}")
_LOWER: dict[Confidence, Confidence] = {"high": "medium", "medium": "low", "low": "low"}


def words(name: str) -> list[str]:
    """The name's words, without case or punctuation."""
    name = _DOTTED.sub(lambda m: m[0].replace(".", ""), name.casefold())
    return re.sub(r"[\W_]+", " ", re.sub(r"['’]", "", name)).split()


def _name_words(name: str) -> list[str]:
    """``words`` without trailing suffixes such as Inc."""
    found = words(name)
    while len(found) > 1 and found[-1] in _SUFFIXES:
        found.pop()
    return found


def name_match(searched: str, applicant: str) -> tuple[Confidence, str] | None:
    """How well the applicant's name matches, or None when it isn't a match.

    Spaces don't count, so "Viz.ai" is "Viz. Ai". A longer name matches when it begins with all of
    the searched name. It is ``low`` when the extra words could name another company.
    """
    target = "".join(_name_words(searched))
    parts = [part for part in _DBA.split(applicant) if words(part)]
    if any("".join(_name_words(part)) == target for part in parts):
        return "high", "Same name"
    for part in parts:
        found = _name_words(part)
        for end in range(1, len(found)):
            if "".join(found[:end]) != target:
                continue
            extra = found[end:]
            if len(parts) == 1 and all(w in _DESCRIPTORS | _SUFFIXES for w in extra):
                return "medium", "The listed name adds only descriptive words to the searched name"
            return "low", "The listed name starts with the searched name but may be another company"
    return None


def check_location(
    match: tuple[Confidence, str],
    *,
    state: str | None,
    city: str | None,
    listed_state: str | None,
    listed_city: str | None,
) -> tuple[Confidence, str]:
    """Lower the confidence by one level if the state or city given disagrees with the listing."""
    confidence, reason = match
    differs = []
    if state and listed_state and state != listed_state.upper():
        differs.append(f"state is {listed_state}, not {state}")
    if city and listed_city and "".join(words(city)) != "".join(words(listed_city)):
        differs.append(f"city is {listed_city}, not {city.strip()}")
    if differs:
        return _LOWER[confidence], f"{reason}; {' and '.join(differs)}"
    return confidence, reason
