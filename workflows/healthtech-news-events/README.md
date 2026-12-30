# healthtech-news-events

## Description

Tracks funding rounds, layoffs, acquisitions and IPOs in health tech. **Collect** scrapes news
listing pages (Healthcare Dive, Fierce Healthcare, MedCity News; see `collect/sources.py`), has
Claude extract the events, and merges the same story from several pages or sites into one row of
`events`.

## Workflow steps

<!-- graph:start (generated: standards/conformance-tests/workflow_interface.py) -->

```mermaid
---
config:
  flowchart:
    curve: linear
---
graph TD;
	__start__([<p>__start__</p>]):::first
	scrape_healthcaredive(scrape_healthcaredive)
	scrape_fierce(scrape_fierce)
	scrape_medcity(scrape_medcity)
	merge(merge)
	export(export)
	__end__([<p>__end__</p>]):::last
	__start__ --> scrape_fierce;
	__start__ --> scrape_healthcaredive;
	__start__ --> scrape_medcity;
	merge --> export;
	scrape_fierce --> merge;
	scrape_healthcaredive --> merge;
	scrape_medcity --> merge;
	export --> __end__;
	classDef default fill:#f2f0ff,line-height:1.2
	classDef first fill-opacity:0
	classDef last fill:#bfb6fc
```

<!-- graph:end -->

| Node | What it does | Components | Clients | Custom logic |
| --- | --- | --- | --- | --- |
| `scrape_*` (one per news site) | Fetches the site's listing pages and extracts the events | [`web_scraper`](../../components/web_scraper/README.md), [`text_to_structured_data`](../../components/text_to_structured_data/README.md) | [`storage`](../../clients/storage/README.md), [`llm`](../../clients/llm/README.md) | Strips navigation and images from the page; builds each event's key |
| `merge` | Combines the same story from several pages or sites into one event | – | – | All of it: matches on company, event type and date, and fills gaps from any copy |
| `export` | Saves the events, and the rows that need review | – | [`database`](../../clients/database/README.md) | Keeps an event's first-seen date and adds new sources to it |

## Workflow params

| Param | Default | What it changes |
| --- | --- | --- |
| `model` | `anthropic/claude-haiku-5.5` | Claude model that extracts the events |
| `use_unlocker` | `False` | Uses Bright Data (paid) when a page is blocked |

## Workflow output

**Table:** `events`, in the workflow's database. One row per company, event type and day, with the
headline, a one-line summary, the amount or headcount when given, and links to every article.

## Integration tests

- **Reads a news site:** loads one real listing page. Passes when at least 5 article links are left
  after cleaning.
- **Runs from start to finish:** runs the whole workflow on one page from one site (Fierce
  Healthcare), to keep the cost low. It uses temporary storage and a temporary database. Passes when
  it finishes with no errors. Calls Claude, so it costs money.

## Evals

The dataset is 12 saved listing pages from the three sites, with 39 known events: 8 funding rounds,
15 acquisitions, 5 IPOs and 11 layoffs. Two of the pages have no events. The pages are cut down, and
the paragraph under each headline is rewritten, because the originals are copyrighted.

A saved event counts as found when its article link, event type and company all match. Each score is
the average over the pages where it applies.

| Metric | What it measures | Target |
| --- | --- | --- |
| `EventsFound` | Share of the real events on the page that it found (pages without events are left out) | 90% |
| `NoExtraEvents` | Share of the events it saved that are real ones, not opinion pieces or ads | 90% |
| `FieldsCorrect` | Share of details, such as the amount raised, that are right in the events it found | 95% |
| `duration_s` | Time per saved page, in seconds (nothing is fetched) | TBD |

## Cost metrics

A paid AI model reads the news pages. Measured on one full run of all three sites with the default
settings, which leave the paid scraper off.

| Metric | What it measures | Target |
| --- | --- | --- |
| `cost_usd` | Cost per workflow run with the default settings, in USD (all three sites, paid scraper off) | TBD |

This comes from a full run (`make run-workflow name=healthtech-news-events`), not from the evals.

## Limitations

- Reads headlines and summaries on listing pages, not full articles.
- Covers three sites. STAT, MobiHealthNews and Healthcare IT News block AI crawlers, and Becker's has
  a captcha.
- A merger can produce one event per party (for example Rush and Endeavor).
- The same story dated differently on two sites becomes two events.
- MedCity News shows no dates, so its events get the date they were fetched.
- Events are never removed.
