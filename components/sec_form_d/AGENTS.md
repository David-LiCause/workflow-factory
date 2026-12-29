# sec_form_d: working notes

Details for using and changing this component. Start with [`README.md`](README.md).

## Dependencies

- **Install:** `uv sync --extra sec`
- **Packages:** `httpx`, `pydantic`
- **Components:** none
- **Env vars and services:** the SEC's EDGAR, with no key. It refuses requests that don't name a
  contact email, so set `SEC_USER_AGENT` to the whole User-Agent, such as
  `Example Co admin@example.com`. The component doesn't read `.env`, so load it into the
  environment first. The value is sent to the SEC and nowhere else.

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

## Notes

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

### Tests

**During development, the only live lookups of this component are for the cases in
[`tests/cases.json`](tests/cases.json).** The owner has approved growing that dataset to about 25
companies. Never run the component on companies outside it or on a workflow's real data. Unit tests use saved search responses for those cases and hand-written
filings, and need no network.

```bash
uv run pytest -m integration components/sec_form_d                   # all, live
uv run pytest -m integration components/sec_form_d -k "live[figma]"  # one
```
