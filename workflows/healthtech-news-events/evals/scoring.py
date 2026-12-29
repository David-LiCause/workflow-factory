"""How Collect's evals score the events saved from one page. Plain Python, so it can be unit tested.

A saved event matches a known one when all three agree:
- the article link (ignoring the query string and a final slash),
- the event type,
- the company, compared the way the workflow's event keys do (case, punctuation and "Inc." don't
  matter), against any of the names the page uses.
Each event is matched once, so a second row for the same event is an extra. A wrong date doesn't
stop a match; it counts against ``fields_correct``.

Each score is None when there is nothing to measure.
"""

from __future__ import annotations

from datetime import date
from typing import Any
from urllib.parse import urlsplit

from healthtech_news_events.collect.keys import normalize_name


def events_found(saved: list, known: list) -> float | None:
    """Share of the page's events that were saved. None for a page without events."""
    return len(match(saved, known)) / len(known) if known else None


def no_extra_events(saved: list, known: list) -> float | None:
    """Share of the saved events that are real. Saving nothing scores 1 on a page without events;
    on a page with events there is nothing to measure, and ``events_found`` is already 0."""
    if not saved:
        return None if known else 1.0
    return len(match(saved, known)) / len(saved)


def fields_correct(saved: list, known: list) -> float | None:
    """Share of the known details that are right, on the events found. None if none were found."""
    checks = [
        is_right(getattr(event, name), value)
        for event, answer in match(saved, known)
        for name, value in answer.details.items()
    ]
    return sum(checks) / len(checks) if checks else None


def match(saved: list, known: list) -> list[tuple[Any, Any]]:
    """Pairs of (saved event, known event), each used at most once."""
    left, pairs = list(saved), []
    for answer in known:
        found = [event for event in left if _same_event(event, answer)]
        if found:
            # If there are two, take the one with the right date; the other is an extra.
            best = max(found, key=lambda event: event.event_date == answer.details["event_date"])
            left.remove(best)
            pairs.append((best, answer))
    return pairs


def is_right(value: Any, expected: Any) -> bool:
    if value is None or expected is None or isinstance(expected, (int, date)):
        return value == expected
    return _names_right(value, expected)


def _same_event(event: Any, answer: Any) -> bool:
    return (
        event.event_type == answer.event_type
        and _link(answer.article_url) in {_link(url) for url in event.article_urls}
        and normalize_name(event.company) in {normalize_name(n) for n in answer.companies}
    )


def _link(url: str) -> tuple[str, str]:
    parts = urlsplit(url.strip())
    return parts.netloc.lower(), parts.path.rstrip("/")


def _names_right(value: str, expected: Any) -> bool:
    """Every required name is given, and every name given is a right one. A longer form of a name
    is fine: "General Catalyst's Customer Value Fund" for "General Catalyst"."""
    given = [normalize_name(name) for name in value.split(";") if name.strip()]
    required = [normalize_name(name) for name in expected.required]
    right = required + [normalize_name(name) for name in expected.optional]
    return (
        bool(given)
        and all(any(_contains(g, name) for g in given) for name in required)
        and all(any(_contains(g, name) for name in right) for g in given)
    )


def _contains(text: str, name: str) -> bool:
    return f" {name} " in f" {text} "
