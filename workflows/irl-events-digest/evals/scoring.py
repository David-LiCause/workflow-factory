"""Scoring for the digest evals: match the events it saved to the calendar's known events.

Plain functions, so the unit tests can check them without pydantic-evals or a model.
A score is None when there is nothing to measure; the eval then leaves it out of the average.

An event is (title key, start). Start is "YYYY-MM-DD HH:MM" in Eastern time, or "YYYY-MM-DD" for
an event with no listed time. ``expected`` holds only the events in the week being read.
"""

from __future__ import annotations

Row = tuple[str, str]


def same_title(a: str, b: str) -> bool:
    """The same words, or one title (of two words or more) inside the other, as when a series name
    or subtitle is added. Case and punctuation are already gone from title keys."""
    short, long = sorted((a, b), key=len)
    return a == b or (" " in short and f" {short} " in f" {long} ")


def same_showing(a: Row, b: Row) -> bool:
    """The same title on the same day."""
    return a[1][:10] == b[1][:10] and same_title(a[0], b[0])


def match(saved: list[Row], expected: list[Row]) -> list[tuple[Row, Row]]:
    """Pairs of (saved, expected) with the same title, each event used once. Prefers the same start,
    then the same day. What is left pairs on title alone, as an event found with a wrong date, but
    a second copy of a showing never stands in for another showing."""
    pairs: list[tuple[Row, Row]] = []
    left_saved, left_expected = list(saved), list(expected)

    def pair(same) -> None:
        for want in list(left_expected):
            found = next((row for row in left_saved if same(row, want)), None)
            if found:
                pairs.append((found, want))
                left_saved.remove(found)
                left_expected.remove(want)

    pair(lambda row, want: row[1] == want[1] and same_title(row[0], want[0]))
    pair(same_showing)
    left_saved = [row for row in left_saved if not any(same_showing(row, e) for e in expected)]
    pair(lambda row, want: same_title(row[0], want[0]))
    return pairs


def events_found(saved: list[Row], expected: list[Row]) -> float | None:
    """Share of the expected events that were saved, whatever their date."""
    return len(match(saved, expected)) / len(expected) if expected else None


def no_extra_events(saved: list[Row], expected: list[Row]) -> float | None:
    """Share of the saved events that are on the calendar in this week. A second copy of an event
    isn't extra: ``no_duplicates`` counts it. In a week with no events, saving nothing scores 1."""
    if not saved:
        return None if expected else 1.0
    matched = [row for row, _ in match(saved, expected)]
    real = [r for r in saved if r in matched or any(same_showing(r, e) for e in expected)]
    return len(real) / len(saved)


def date_and_time_correct(saved: list[Row], expected: list[Row]) -> float | None:
    """Share of the events found whose date and start time are right."""
    pairs = match(saved, expected)
    return sum(row[1] == want[1] for row, want in pairs) / len(pairs) if pairs else None


def no_duplicates(saved: list[Row]) -> bool:
    """No event is saved twice on one day. No calendar here repeats a title within a day."""
    return not any(same_showing(a, b) for i, a in enumerate(saved) for b in saved[i + 1 :])
