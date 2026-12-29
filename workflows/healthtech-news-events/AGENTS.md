---
requires_integration_tests: true  # talks to an API, website or database
requires_evals: true  # an AI model produces the output
---

# healthtech-news-events: working notes

Details for running and changing this workflow. Start with [`README.md`](README.md).

## Run

```bash
uv run python -m healthtech_news_events.collect   # from the workspace root
```

Needs the local browser (`uv run crawl4ai-setup`, once) and Claude credentials
(`ANTHROPIC_API_KEY` or an `ant auth login` sign-in). `use_unlocker` also needs the Bright Data
settings in [`web_scraper`](../../components/web_scraper/README.md).

To change a setting, set it in LangGraph Studio, or pass `Context(...)` to `graph.invoke`; the
command above uses the defaults.

## Reruns

A rerun on the same day reuses the day's page snapshots and cached extractions, so it makes no
fetches or API calls. To fetch a page again, delete its file in
`data/storage/healthtech-news-events/snapshots/news/`.

## Notes

- The sites are listed in `collect/sources.py`; each becomes one `scrape_<name>` node.
- Check `robots.txt` and the terms of use before adding a site.
- Rows that failed validation or had low confidence go to `review_queue`, not `events`.
- `evals/pages.py` lists the pages, their known events, and how the pages were cut down and labelled.
  The pages are in `evals/cases/`.
- `evals/scoring.py` says how a saved event is matched to a known one. A wrong date counts against
  `FieldsCorrect`, not `EventsFound`.
- To add a page, save it as the workflow would (fetch, then `clean_markdown`), rewrite the paragraphs
  under the headlines, and write its events down by reading it. Don't use the workflow's own output.
- No saved page has relative dates ("2 hours ago"), because the sites didn't show any.

## Reference

<!-- interface:start (generated: standards/conformance-tests/workflow_interface.py) -->

### Settings

`Context` (`context.py`): settings for a run. Fields left out use their defaults.

| Field | Type | Default | Description |
| --- | --- | --- | --- |
| `storage_root` | `str` | computed | Local path or bucket URL for page snapshots and the extraction cache. Default: $HEALTHTECH_NEWS_EVENTS_STORAGE_ROOT, else data/storage/healthtech-news-events. |
| `database_url` | `str` | computed | SQLAlchemy URL for the events and review_queue tables. Default: $HEALTHTECH_NEWS_EVENTS_DATABASE_URL, else sqlite:///data/db/healthtech-news-events/events.db. |
| `model` | `str` | `'claude-haiku-5-5'` | Claude model used for extraction |
| `run_date` | `date` | computed | Date recorded on rows and snapshots. Default: today. |
| `use_unlocker` | `bool` | `False` | Fall back to Bright Data when a page is blocked (paid; off by default) |

### `collect` tables

**`events`** (`Event`): A row of the ``events`` table: Collect's output. Key: ``key``. One row per company, event type and day; the same event on several sites merges into one.

| Field | Type | Default | Description |
| --- | --- | --- | --- |
| `key` | `str` | required | `<normalized company>\|<event_type>\|<event_date>`. |
| `company` | `str` | required | The company the event is about, as first written. |
| `event_type` | `Literal['funding', 'layoff', 'acquisition', 'ipo']` | required | funding, layoff, acquisition or ipo. |
| `event_date` | `date` | required | The article's publication date. |
| `headline` | `str` | required | Headline of the first article found. |
| `summary` | `str` | `''` | One line on the event, from the page. |
| `amount_usd` | `int \| None` | `None` | Round size, deal value or IPO amount, in USD; null if not given. |
| `employees_affected` | `int \| None` | `None` | Jobs cut, for a layoff; null if not given. |
| `counterparty` | `str` | `''` | Acquirer, or named investors; empty otherwise. |
| `sources` | `list[str]` | `list()` | News sources that reported it, e.g. fierce. |
| `article_urls` | `list[str]` | `list()` | Every article's URL. |
| `source_files` | `list[str]` | `list()` | Page snapshots it came from, under the storage root. |
| `extraction_confidence` | `float` | required | LLM confidence, 0-1: lowest across copies. |
| `first_seen` | `date \| None` | `None` | Run date of the first run that found it. |

**`review_queue`** (`ReviewItem`): A row that was not loaded, with the reason. Key: ``(source_file, item)``.

| Field | Type | Default | Description |
| --- | --- | --- | --- |
| `source_file` | `str` | required | Page snapshot the row came from. |
| `item` | `int` | required | 1-based position among this file's review items. |
| `kind` | `str` | required | validation_error or low_confidence. |
| `reason` | `str` | required | Why the row was not loaded. |
| `raw` | `dict[str, Any] \| str` | required | The row as the LLM returned it. |
| `extraction_confidence` | `float \| None` | `None` | LLM confidence, 0-1. |

<!-- interface:end -->
