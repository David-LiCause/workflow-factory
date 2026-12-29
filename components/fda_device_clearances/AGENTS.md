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

**During development, the only live lookups of this component are for the 27 cases in
[`tests/cases.json`](tests/cases.json).** Never run it on other companies, larger lists or a
workflow's real data. One full run makes about 60 requests, so don't repeat it needlessly: openFDA
allows 1,000 a day without a key. Unit tests use saved responses for 8 of the cases, without contact
names, and hand-written records, and need no network.

In a case, `numbers` are devices that must be found, and `other_companies` are devices of companies
with similar names, which must be left out or marked `low`. Take both from the FDA's own pages or a
direct openFDA query, never from this component, and record the `source` and the date `checked`.

**Three cases fail for now.** Their known answers are right, so fix the component, not the cases:

| Case | Why it fails |
| --- | --- |
| `akili` | "Akili Interactive Labs, Inc." is marked `low`, because "Interactive" isn't a descriptive word |
| `idx` | "Idx Systems Corp.", another company, is marked `medium`, because "Systems" is one. Giving the state avoids it (`idx_in_iowa`) |
| `true_digital_surgery` | The "D.B.A" spelling in "Digital Surgery Systems, Inc. (D.B.A True Digital Surgery)" isn't recognized |

```bash
uv run pytest -m integration components/fda_device_clearances                # all, live
uv run pytest -m integration components/fda_device_clearances -k "live[eko]"  # one
```
