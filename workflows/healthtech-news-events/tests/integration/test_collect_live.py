"""Integration tests for Collect: one real listing page, first through the scraper and cleaning
only (free), then through the whole workflow with the real model (paid).

They check that it works, not how good the extraction is. They need the local browser
(`uv run crawl4ai-setup`, once); the second also needs Claude credentials, and fails without them.
Run: `uv run pytest -m integration workflows/healthtech-news-events`
"""

from __future__ import annotations

import dataclasses

import pytest

from components.web_scraper import WebScraperInput, web_scraper
from healthtech_news_events.collect.cleaning import clean_markdown
from healthtech_news_events.collect.graph import build_graph
from healthtech_news_events.collect.nodes import MIN_CHARS
from healthtech_news_events.collect.sources import SOURCES
from healthtech_news_events.context import USER_AGENT, Context
from healthtech_news_events.models import EVENTS_TABLE, Event

pytestmark = pytest.mark.integration


def test_a_listing_page_loads_and_cleans_to_headlines() -> None:
    _, url = SOURCES[0].pages[0]
    result = web_scraper(
        WebScraperInput(
            url=url,
            formats=["markdown"],
            min_chars=MIN_CHARS,
            user_agent=USER_AGENT,
            backends=["crawl4ai"],
        )
    )

    assert result.output.ok, result.output.failures
    text = clean_markdown(result.output.markdown or "")
    assert text.startswith("#"), text[:200]  # starts at the first linked headline
    assert text.count("](http") >= 5  # several article links survive cleaning


def test_runs_from_start_to_finish(
    tmp_path, require_anthropic_credentials, record_property
) -> None:
    fierce = next(s for s in SOURCES if s.name == "fierce")  # the shortest pages, so the cheapest
    source = dataclasses.replace(fierce, pages=fierce.pages[:1])
    context = Context(
        storage_root=str(tmp_path / "storage"),
        database_url=f"sqlite:///{tmp_path}/live.db",
        use_unlocker=False,
    )

    state = build_graph([source]).invoke({}, context=context)
    record_property("cost_usd", sum(m.cost_usd for m in state.get("metrics", [])))

    assert not state.get("errors")
    assert len(state["snapshots"]["fierce"]) == 1
    assert sum(m.llm_calls for m in state["metrics"]) >= 1
    # The page may have no events that day, so only check that what it found was saved.
    assert len(context.db.read(EVENTS_TABLE, Event)) == len(state["events"])
