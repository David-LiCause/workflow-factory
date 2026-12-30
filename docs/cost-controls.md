# Cost controls

Two services charge per use: OpenRouter and Bright Data. **Each has a hard limit set in its own
portal, not in our code,** so a bug or a runaway agent can't get past it.

| Service | Used for | Limit | Where to change it |
| --- | --- | --- | --- |
| OpenRouter | Every LLM call: Claude, OpenAI and Gemini | Dollars per day, on the API key | [API keys](https://openrouter.ai/settings/keys) |
| Bright Data | Web pages that block the local browser | Requests per day, on the zone (`BRIGHTDATA_ZONE`) | [Zones](https://brightdata.com/cp/zones) |

The portals hold the current limits, so the amounts aren't repeated here.

## LLM calls: OpenRouter

- All LLM calls go through the [`llm` client](../clients/llm/README.md) with one key,
  `OPENROUTER_API_KEY`. Tests, evals, workflows and agents share its daily limit.
- **When the limit is reached,** calls raise `BudgetExceededError` and the workflow run stops. The limit
  resets at midnight UTC.
- Spending can go slightly over, because calls that are already running still finish.
- Don't add keys for Anthropic, OpenAI or Gemini. Calls made with them would bypass the limit.

## Web scraping: Bright Data

- Scraping tries a free local browser first. Bright Data is only the fallback, at about $0.0015 a
  request.
- Workflows have it off by default (`use_unlocker`).
- **When the limit is reached,** pages that need Bright Data fail, and the error says the usage limit is
  reached. Other pages still load in the local browser.
- Setup and pricing: [`brightdata-setup.md`](../components/web_scraper/docs/brightdata-setup.md).

## Other services

These don't charge per call, but their account settings can lead to a bill.

| Service | Keep costs down by |
| --- | --- |
| Claude subscription (coding agents) | Turning off extra usage, or capping it |
| Supabase (database) | Staying on the free plan, or keeping the spend cap on if it's a paid plan |
| GitHub Actions | Setting the Actions budget to $0. Public repos are free; private ones get a monthly allowance |

The FDA, SEC, arXiv and Gmail services are free.

## Rules for agents

- **If a limit is reached, stop.** Don't retry or look for a way around it. Say so in the pull request.
- **The scheduled agent makes no paid calls.** It writes integration tests and evals, and a person runs
  them.
- **Check cheaply first.** Run the unit tests, which are free, before anything paid.
- **A new paid service needs its own limit,** set in its portal before first use. Add it to this page.

## Checking what was spent

Integration tests, evals and workflow runs save their cost to the metrics database, and the web app
shows it. The OpenRouter and Bright Data portals have the actual charges.
