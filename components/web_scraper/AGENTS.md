# web_scraper: working notes

Details for using and changing this component. Start with [`README.md`](README.md).

## Dependencies

- **Install:** `uv sync --extra scraper`, then once: `uv run crawl4ai-setup` (downloads Chromium;
  if Playwright complains about a missing browser build, re-run it)
- **Packages:** `crawl4ai`, `httpx`
- **Components:** none
- **Env vars and services:** Bright Data Web Unlocker for the fallback: `BRIGHTDATA_API_KEY` and
  `BRIGHTDATA_ZONE` (see `.env.example`; load them into your shell, since the component does not
  read `.env`). Without them the fallback fails and says so in `failures`. Leave it out with
  `backends=["crawl4ai"]`. Costs and sign-up: [docs/brightdata-setup.md](docs/brightdata-setup.md).

## Using it in LangGraph

A thin node: read from state, call the component, return a state update.

```python
from typing import TypedDict

from langgraph.graph import StateGraph

from components.web_scraper import WebScraperInput, web_scraper


class State(TypedDict, total=False):
    url: str
    markdown: str
    content_sha256: str
    scrape_error: str | None


def scrape_page(state: State) -> dict:
    page = web_scraper(WebScraperInput(url=state["url"], formats=["markdown"])).output
    if not page.ok:
        return {"scrape_error": "; ".join(page.failures)}
    return {"markdown": page.markdown, "content_sha256": page.content_sha256, "scrape_error": None}


graph = StateGraph(State)
graph.add_node("scrape_page", scrape_page)
```

## Notes

A page that can't be fetched is not an error: `ok` is false and `failures` says why each backend
failed. `Result.metrics` reports `cost_usd` (Bright Data, $0.0015 per request) and
`service_calls`, e.g. `{"crawl4ai": 1, "brightdata": 2}`.

| `PageAction` | Crawl4AI | Bright Data |
| --- | --- | --- |
| `PageAction(kind="scroll_to_bottom")` | Scrolls to load lazy content | Ignored, with a warning |
| `PageAction(kind="scroll_until_stable", max_iterations=20)` | Scrolls until the page stops growing (infinite scroll) or the cap is hit | Ignored, with a warning |
| `PageAction(kind="click_until_gone", selector="button.more")` | Clicks until the element is gone or the cap is hit | Ignored, with a warning |
| `PageAction(kind="click_until_gone", text="Load more")` | Clicks the visible button or link with that label (optionally within `selector`) until none is left | Ignored, with a warning |
| `PageAction(kind="wait_for", selector=".item")` or `PageAction(kind="wait_for", js="window.ready")` | Waits for it (only the first is used) | Ignored, with a warning |

### Known behavior

- Each call opens and closes its own browser, so calls share nothing. Cap parallel calls if you
  run many at once (each is a Chromium process).
- Crawl4AI has its own anti-bot check: a very small page (a few dozen visible characters) can
  fail as "blocked" and escalate. Set `required_selector` so the page is fully rendered first.
- Web Unlocker does not report redirects, so `final_url` equals `url` for that backend.
- The `required_selector` validation is a substring check, not a real CSS match.

### Saving a snapshot

To keep a snapshot, write the page with the `storage` client, for example
`Storage("data").write_text(f"snapshots/{host}_{date}.md", page.markdown)`.

### Tests

Integration tests use real Chromium, a local server, one Crawl4AI fetch of `https://example.com`,
one Bright Data request (free tier) to the same page, and the 11 real websites below. They fail,
rather than skip, when Chromium or the Bright Data env vars are missing.

#### Real websites

The pages and their expected text are in `tests/integration/test_websites_live.py`. Each is fetched
once, as Markdown only, so a run normally makes 5 Bright Data requests here (about $0.0075), one per
hard page. Levels were checked on 2026-12-29 with a plain HTTP request and with the local browser.
Harvard Book Store's and MIT Museum's levels come from the `irl-events-digest` runs of 2026-12-24.

| Level | Site | Why it is at this level | Why we may fetch it |
| --- | --- | --- | --- |
| Easy | RFC Editor | A plain request gets the page | `robots.txt` allows it |
| Easy | Python PEPs | A plain request gets the page | No `robots.txt`; PEP 20 is public domain |
| Easy | NIST | A plain request gets the page | `robots.txt` allows it; US government page |
| Medium | Quotes to Scrape | JavaScript adds the quotes | A practice site for scrapers |
| Medium | medRxiv | A plain request gets a 403; the local browser gets the page | `robots.txt` allows it; its FAQ welcomes machine analysis |
| Medium | EUR-Lex | A plain request gets an empty page with a JavaScript check, which the local browser passes | Its legal notice allows reuse; `robots.txt` is behind the same check, so unread |
| Hard | ScrapingCourse | Cloudflare challenge blocks the local browser | A practice page for this; `robots.txt` allows it |
| Hard | Council of the EU | Cloudflare challenge blocks the local browser | Its copyright notice allows reuse; `robots.txt` is blocked too, so unread |
| Hard | Légifrance | Cloudflare challenge blocks the local browser | Its content has an open licence (Etalab 2.0); `robots.txt` is blocked too, so unread |
| Hard | Harvard Book Store | Cloudflare challenge blocks the local browser | The owner asked for it (issue #75). `robots.txt` allows `/events` for general agents but disallows AI crawlers and agents; terms unread (403) |
| Hard | MIT Museum | Refuses automated requests (429) | The owner asked for it (issue #75). `robots.txt` and terms are blocked, so unread |

- The easy and medium texts were read on the pages. The first three hard ones come from search
  results and other copies of the text, since the pages can't be opened without Bright Data. The
  Harvard Book Store and MIT Museum ones were read in a normal browser on 2026-12-30.
- The Harvard Book Store URL is the page for one month. The text was read on `/events`, which then
  showed that month.
- If a page fails, open it first: the site may have changed its text or its protection. Replace a
  page that has moved to another level, since its cost counts towards that level's average.
