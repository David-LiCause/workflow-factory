# fda_device_clearances: working notes

Details for using and changing this component. Start with [`README.md`](README.md).

## Dependencies

- **Install:** `uv sync --extra fda`
- **Packages:** `httpx`, `pydantic`
- **Components:** none
- **Env vars and services:** [openFDA](https://open.fda.gov/apis/device/). It needs no key.
  `OPENFDA_API_KEY` is optional and raises the daily limit. The component doesn't read `.env`, so
  load it into the environment first.

## Using it in LangGraph

A thin node: read from state, call the component, return a state update.

```python
from typing import TypedDict

from langgraph.graph import StateGraph

from components.fda_device_clearances import (
    Device,
    FdaDeviceClearancesInput,
    fda_device_clearances,
)


class State(TypedDict, total=False):
    company_name: str
    devices: list[Device]
    devices_error: str | None


def find_devices(state: State) -> dict:
    output = fda_device_clearances(
        FdaDeviceClearancesInput(company_name=state["company_name"])
    ).output
    return {"devices": output.devices, "devices_error": output.failure}


graph = StateGraph(State)
graph.add_node("find_devices", find_devices)
```

## Notes

- **Matching:** names are compared without case, spaces, punctuation or suffixes such as Inc. and
  Ltd.

  | `match_confidence` | When |
  | --- | --- |
  | `high` | Same name, or the same as a "d/b/a" name |
  | `medium` | The listed name adds only descriptive words, such as Medical, Health or AI |
  | `low` | The listed name adds other words, or has a "d/b/a" name: it may be another company |

  A `state` or `city` that disagrees with the listing lowers it by one. A name that doesn't start
  with yours isn't a match. `total_found` includes `low` matches, so filter on `match_confidence`.
- **PMAs:** a PMA and its supplements are one device, described by its original approval.
  `supplements` counts the later records that openFDA lists under the same applicant.
- **Failures:** if any request fails, the whole call does, so a partial list is never returned as
  complete.
- **Rate limit:** at most 200 requests a minute (openFDA allows 240), shared by every call in one
  process. Separate processes don't share it. Without a key openFDA also allows only 1,000 a day.
- **Metrics:** `cost_usd` is 0, and `service_calls["openfda"]` counts the requests: at least one
  for 510(k) and one for PMA.

### Tests

**During development, the only live lookups of this component are for the 8 cases in
[`tests/cases.json`](tests/cases.json).** Never run it on other companies, larger lists or a
workflow's real data. Unit tests use saved responses for those cases, without contact names, and
hand-written records, and need no network.

```bash
uv run pytest -m integration components/fda_device_clearances                # all 8, live
uv run pytest -m integration components/fda_device_clearances -k "live[eko]"  # one
```
