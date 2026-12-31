---
requires_integration_tests: true  # talks to an API, website or database
requires_evals: false  # an AI model produces the output
---

# web_scraper

## Description

Fetch a web page, including JavaScript-rendered content, as Markdown, HTML and/or a screenshot.
A local headless browser (Crawl4AI) goes first; if it fails or the page looks like a bot-challenge
page, the fetch escalates to a Bright Data Web Unlocker fallback. Rules are in
[SPEC.md](SPEC.md).

## Use cases

- Fetch news sites, listing pages or company sites that need JavaScript, as Markdown ready for an LLM.
- Get past bot checks by escalating to Bright Data only when the local browser fails.
- Scroll or click "load more" before capturing the page, with page actions.

<!-- interface:start (generated: standards/conformance-tests/component_interface.py) -->

## Inputs

| Field | Type | Default | Description |
| --- | --- | --- | --- |
| `url` | text | required | The page to fetch. |
| `formats` | any of `markdown`, `html`, `screenshot` | `markdown`, `html` | What to capture: any of markdown, html, screenshot. Only these are filled in. |
| `actions` | list of `PageAction` | optional | Browser steps run before capture, in order (Crawl4AI only). |
| `required_selector` | text | optional | A CSS selector that must be on the page; Crawl4AI waits for it first. Checked as a substring of the HTML, not a real CSS match. |
| `min_chars` | number | `1500` | Shorter content (Markdown, else HTML) counts as a failed fetch. |
| `timeout_s` | number | `60.0` | Page timeout, in seconds. |
| `render` | true/false | `True` | Run JavaScript in the browser (Crawl4AI). |
| `user_agent` | text | optional | Browser user agent (Crawl4AI); None keeps the browser's own. |
| `backends` | any of `crawl4ai`, `brightdata` | `crawl4ai`, `brightdata` | Backends to try, in order; each next one only when the ones before fail. crawl4ai is a local headless browser; brightdata is Bright Data's paid Web Unlocker. |

## Outputs

| Field | Type | Description |
| --- | --- | --- |
| `ok` | true/false | True if a backend returned a valid page. |
| `url` | text | The requested URL. |
| `final_url` | text or none | The URL after redirects (Bright Data doesn't report them). |
| `status` | number or none | The page's HTTP status. |
| `backend` | one of `crawl4ai`, `brightdata` or none | The backend that produced the page. |
| `fetched_at` | date and time or none | When the page was fetched, in UTC. |
| `markdown` | text or none | The page as Markdown, if requested. |
| `html` | text or none | The page's HTML, if requested. |
| `screenshot_png` | bytes or none | A full-page PNG screenshot, if requested (Crawl4AI only). |
| `content_sha256` | text or none | SHA-256 of the Markdown (else the HTML), for spotting changed pages. |
| `warnings` | list of text | Notes from the backend, e.g. actions Bright Data ignored. |
| `failures` | list of text | Why each backend tried before this one failed, as `<backend>: <reason>`. When ok is false, why every backend failed. |

### Metrics

| Field | Type | Description |
| --- | --- | --- |
| `cost_usd` | number | Total cost of the call, in US dollars. |
| `duration_s` | number | How long the call took, in seconds. |
| `llm_calls` | number | How many LLM requests it made. |
| `input_tokens` | number | LLM tokens sent. |
| `output_tokens` | number | LLM tokens received. |
| `service_calls` | count per service | Requests to each outside service, such as `{"brightdata": 3}`. |

<!-- interface:end -->

## Example

```python
from components.web_scraper import PageAction, WebScraperInput, web_scraper

result = web_scraper(
    WebScraperInput(
        url="https://example.com/portfolio",
        formats=["markdown"],  # one Bright Data request instead of two if it escalates
        actions=[PageAction(kind="click_until_gone", text="Load more")],
        required_selector=".portfolio-item",
        min_chars=500,
    )
)

page = result.output
if page.ok:
    print(page.backend, page.status, page.markdown)
else:
    print("failed:", page.failures)
result.metrics  # cost_usd, duration_s, service_calls
```

## Integration tests

- **Reads pages that need JavaScript:** loads test pages in a real browser. Passes when content
  added by JavaScript, scrolling or "load more" is captured.
- **Works on the live web:** fetches a real page with the local browser, and again with Bright Data.
  Passes when each returns the page's text.
- **Falls back when blocked:** loads a bot-challenge page. Passes when it switches to Bright Data,
  which is simulated in this test.
- **Reads real websites:** fetches 11 public pages at 3 levels of bot protection. Bright Data is used
  only if the local browser fails. Passes when each page's main text is returned.

| Level | Protection | Websites |
| --- | --- | --- |
| Easy | None | RFC Editor, Python PEPs, NIST |
| Medium | Basic bot checks, or content that needs JavaScript | Quotes to Scrape, medRxiv, EUR-Lex |
| Hard | Strong bot protection, such as a challenge page | ScrapingCourse, Council of the EU, Légifrance, Harvard Book Store, MIT Museum |

## Evals

**Not applicable:** no AI model produces the output.

## Cost metrics

A page is free unless it needs Bright Data, a paid service that costs $0.0015 per request. Measured
on 11 real websites: 3 easy, 3 medium and 5 hard.

| Metric | What it measures | Target |
| --- | --- | --- |
| `cost_usd`, easy | Average cost per easy page, in USD | None, reported only |
| `cost_usd`, medium | Average cost per medium page, in USD | None, reported only |
| `cost_usd`, hard | Average cost per hard page, in USD | None, reported only |

## Limitations

- Page actions, such as scrolling or clicking "load more", work only in the local browser. Bright Data
  ignores them, with a warning.
- The Bright Data fallback is paid ($0.0015 per request) and needs an account.
- When the Bright Data zone reaches its usage limit, pages that need it fail, and `failures` says so.
- Bright Data doesn't report redirects.
- A very small page can be mistaken for a blocked one.
- `required_selector` is checked as text in the HTML, so it can match the wrong thing.
