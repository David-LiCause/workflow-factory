"""Unit tests for the evals' scoring and pages. No model, network or pydantic-evals."""

from __future__ import annotations

import re
import runpy
from datetime import date
from pathlib import Path
from types import SimpleNamespace

import pytest

from healthtech_news_events.collect.cleaning import clean_markdown
from healthtech_news_events.collect.sources import SOURCES
from healthtech_news_events.models import Event

EVALS = Path(__file__).parents[2] / "evals"
scoring = SimpleNamespace(**runpy.run_path(str(EVALS / "scoring.py")))
pages = SimpleNamespace(**runpy.run_path(str(EVALS / "pages.py")))

DAY = date(2026, 12, 1)
ACME = pages.KnownEvent(
    ("Acme Health", "Acme"),
    "funding",
    "https://news.example/acme/",
    {
        "event_date": DAY,
        "amount_usd": 50_000_000,
        "counterparty": pages.Names(("Big Ventures",), ("Small Fund",)),
    },
)
BETA = pages.KnownEvent(
    ("Beta Care",),
    "layoff",
    "https://news.example/beta/",
    {"event_date": DAY, "employees_affected": None},
)


def saved(company="Acme Health, Inc.", **fields) -> Event:
    values = {
        "key": "",
        "company": company,
        "event_type": "funding",
        "event_date": DAY,
        "headline": "",
        "amount_usd": 50_000_000,
        "counterparty": "Big Ventures",
        "article_urls": ["https://news.example/acme"],
        "extraction_confidence": 0.9,
    }
    return Event(**{**values, **fields})


def saved_beta(**fields) -> Event:
    return saved(
        "Beta Care",
        event_type="layoff",
        amount_usd=None,
        counterparty="",
        **{"article_urls": ["https://news.example/beta/?utm=x"], **fields},
    )


def scores(events, known) -> tuple:
    """(found, no extra, fields)"""
    return (
        scoring.events_found(events, known),
        scoring.no_extra_events(events, known),
        scoring.fields_correct(events, known),
    )


@pytest.mark.parametrize(
    ("events", "known", "result"),
    [
        pytest.param([saved_beta(), saved()], [ACME, BETA], (1, 1, 1), id="perfect"),
        pytest.param([saved("ACME")], [ACME], (1, 1, 1), id="another right name"),
        pytest.param([saved()], [ACME, BETA], (0.5, 1, 1), id="missed one"),
        pytest.param([saved(), saved("Opinion Co")], [ACME], (1, 0.5, 1), id="extra"),
        pytest.param(
            [saved(event_date=date(2026, 12, 2)), saved()], [ACME], (1, 0.5, 1), id="saved twice"
        ),
        pytest.param([saved("Big Ventures")], [ACME], (0, 0, None), id="wrong company"),
        pytest.param([saved(event_type="ipo")], [ACME], (0, 0, None), id="wrong type"),
        pytest.param(
            [saved(article_urls=["https://news.example/other"])],
            [ACME],
            (0, 0, None),
            id="wrong article",
        ),
        pytest.param(
            [saved(event_date=date(2026, 11, 1), amount_usd=None)],
            [ACME],
            (1, 1, pytest.approx(1 / 3)),
            id="wrong date and amount",
        ),
        pytest.param(
            [saved_beta(employees_affected=120)], [BETA], (1, 1, 0.5), id="made-up headcount"
        ),
        pytest.param([], [ACME], (0, None, None), id="nothing saved"),
        pytest.param([], [], (None, 1, None), id="no events, none saved"),
        pytest.param([saved()], [], (None, 0, None), id="no events, one saved"),
    ],
)
def test_scores(events, known, result):
    assert scores(events, known) == result


@pytest.mark.parametrize(
    ("counterparty", "right"),
    [
        ("Big Ventures", True),
        ("small fund; Big Ventures' Growth Fund", True),
        ("Small Fund", False),  # the lead is missing
        ("Big Ventures; Someone Else", False),
        ("", False),
    ],
)
def test_investors(counterparty, right):
    names = ACME.details["counterparty"]
    assert scoring.is_right(counterparty, names) is right


def test_any_named_investor_will_do_when_there_is_no_lead():
    names = pages.Names(optional=("Big Ventures", "Small Fund"))
    assert scoring.is_right("Small Fund", names)
    assert not scoring.is_right("", names)


def test_every_page_has_a_file_and_every_file_a_page():
    names = [page.name for page in pages.PAGES]
    assert sorted(names) == sorted(p.stem for p in (EVALS / "cases").glob("*.md"))


@pytest.mark.parametrize("page", pages.PAGES, ids=lambda page: page.name)
def test_the_known_answers_are_on_the_page(page):
    text = (EVALS / "cases" / f"{page.name}.md").read_text(encoding="utf-8")
    links = set(re.findall(r"^#{2,4}\s+\[.*?\]\((\S+?)\)", text, re.MULTILINE))

    assert clean_markdown(text) == text.strip()  # as the workflow gives it to the model
    assert page.source in {source.name for source in SOURCES}
    for event in page.events:
        assert event.article_url in links
        assert event.companies[0] in text
        day = event.details["event_date"]
        assert (
            day == page.fetched
            or re.search(rf"{day:%b}\.? {day.day}, {day.year}", text)
            or (re.search(rf"{day:%B} {day.day}, {day.year}", text))
        )
        names = event.details.get("counterparty", pages.Names())
        assert all(name in text for name in names.required + names.optional)


def test_the_dataset_covers_every_event_type_and_pages_without_events():
    types = {event.event_type for page in pages.PAGES for event in page.events}
    assert types == {"funding", "layoff", "acquisition", "ipo"}
    assert any(not page.events for page in pages.PAGES)
