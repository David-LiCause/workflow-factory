---
requires_integration_tests: true  # talks to an API, website or database
requires_evals: false  # an AI model produces the output
---

# sec_form_d

## Description

Find a company's Form D filings: the notice a company files with the SEC after raising money
privately. It is a free, official source for the amount and date of a raise, with a confidence
that each filer is the company you meant.

## Use cases

- Check or fill in the amount and date of a private raise.
- List a company's past raises, newest first.

**Known limits:**

- Many companies never file, so an empty result doesn't show that a company raised nothing.
- Some file under another legal name (Airtable files as Formagrid), which this doesn't find.
- Form D gives neither the round name nor the investors.
- An offering amount is what the company reported, and an amendment restates an earlier filing, so
  don't add the amounts of different filings together.
- Companies with the same name can't be told apart without `state` or `city`, and a company that
  moved is given lower confidence for its older filings.

## Interface

<!-- interface:start (generated: standards/conformance-tests/component_interface.py) -->

```python
def sec_form_d(input: SecFormDInput) -> Result[SecFormDOutput]
```

Find a company's Form D filings: its notices to the SEC of money raised privately.

Returns the filings of companies whose name is, or starts with, ``company_name``, newest
first, leaving out investment funds. Check ``match_confidence`` before using one. No filings
is ``ok=True`` with an empty list. A missing SEC_USER_AGENT, or a refused, failed or
malformed response, is ``ok=False`` with the reason and no filings.

**Input:** `SecFormDInput`

| Field | Type | Default | Description |
| --- | --- | --- | --- |
| `company_name` | `str` | required | The company's name, as it is likely to file. |
| `state` | `str \| None` | `None` | Two-letter state or country code as EDGAR uses it, such as MA. |
| `city` | `str \| None` | `None` | The company's city, to help pick the right one. |
| `max_filings` | `int` (>= 1) | `10` | The most filings to return, newest first. |

**Output:** `SecFormDOutput`, in `Result.output`, next to the standard `Result.metrics`

| Field | Type | Default | Description |
| --- | --- | --- | --- |
| `ok` | `bool` | required | False when the SEC could not be searched or read. |
| `failure` | `str \| None` | `None` | Why it failed; None when ok. |
| `filings` | `list[Filing]` | `[]` | Matching filings, newest first. |

<!-- interface:end -->

- **Matching:** names are compared without case, punctuation or suffixes such as Inc. and LLC.

  | `match_confidence` | When |
  | --- | --- |
  | `high` | Same name |
  | `medium` | The filer's name starts with yours and has more words |

  A `state` or `city` that disagrees with the filing lowers it by one, so `low` is a longer name in
  another place. A name that only mentions yours isn't a match.
- **Funds:** filers in the "Pooled Investment Fund" industry group, or named "a Series of" or
  "SPV", are left out.
- **Failures:** one filing that can't be fetched or read fails the whole call, so a partial list
  is never returned as complete. So does a name with more than 1,000 search results.
- **Rate limit:** at most 5 requests a second (the SEC allows 10), shared by every call in one
  process. Separate processes don't share it.
- **Metrics:** `cost_usd` is 0, and `service_calls["sec"]` counts the requests: one for each page
  of the search and one for each filing opened.

## Dependencies

- **Install:** `uv sync --extra sec`
- **Packages:** `httpx`, `pydantic`
- **Components:** none
- **Env vars and services:** the SEC's EDGAR, with no key. It refuses requests that don't name a
  contact email, so set `SEC_USER_AGENT` to the whole User-Agent, such as
  `Example Co admin@example.com`. The component doesn't read `.env`, so load it into the
  environment first. The value is sent to the SEC and nowhere else.

### Tests

**During development, the only live lookups of this component are for the 8 cases in
[`tests/cases.json`](tests/cases.json).** Never run it on other companies, larger lists or a
workflow's real data. Unit tests use saved search responses for those cases and hand-written
filings, and need no network.

```bash
uv run pytest -m integration components/sec_form_d                   # all 8, live
uv run pytest -m integration components/sec_form_d -k "live[figma]"  # one
```

## Example

```python
from components.sec_form_d import SecFormDInput, sec_form_d

result = sec_form_d(SecFormDInput(company_name="Cohere Health", city="Boston", state="MA"))

if not result.output.ok:
    print(result.output.failure)
for filing in result.output.filings:
    print(filing.filing_date, filing.total_offering_amount, filing.match_confidence, filing.url)
```

## Using it in LangGraph

A thin node: read from state, call the component, return a state update.

```python
from typing import TypedDict

from langgraph.graph import StateGraph

from components.sec_form_d import Filing, SecFormDInput, sec_form_d


class State(TypedDict, total=False):
    company_name: str
    filings: list[Filing]
    filings_error: str | None


def find_filings(state: State) -> dict:
    output = sec_form_d(SecFormDInput(company_name=state["company_name"])).output
    return {"filings": output.filings, "filings_error": output.failure}


graph = StateGraph(State)
graph.add_node("find_filings", find_filings)
```
