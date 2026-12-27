---
requires_integration_tests: true  # talks to an API, website or database
requires_evals: false  # an AI model produces the output
---

# fda_device_clearances

## Description

Find the medical devices the FDA has cleared or approved for a company: its 510(k) clearances, De
Novo decisions and premarket approvals (PMAs). It is a free, official source for a company's
regulatory progress, with a confidence that each applicant is the company you meant.

## Use cases

- Check whether a company has an FDA-cleared product, and when it got one.
- List a company's devices, newest first.

**Known limits:**

- No result doesn't prove that a company has no clearance.
- Devices may be listed under a parent or former name, which this doesn't find.
- openFDA data isn't validated, and isn't for making decisions about medical care.
- Spacing can hide a match: "HeartFlow" finds "Heart Flow", but "Heart Flow" doesn't find
  "HeartFlow".
- A name with an apostrophe may be missed.
- Humanitarian device exemptions, listed with the PMAs, are reported as `pma`.
- Drugs, recalls, adverse events and devices that need no clearance aren't covered.

## Interface

<!-- interface:start (generated: standards/conformance-tests/component_interface.py) -->

```python
def fda_device_clearances(input: FdaDeviceClearancesInput) -> Result[FdaDeviceClearancesOutput]
```

Find the medical devices the FDA has cleared or approved for a company.

Returns 510(k) clearances, De Novo decisions and PMAs, newest first, of applicants whose name
is, or starts with, ``company_name``. Check ``match_confidence`` before using one. No devices
is ``ok=True`` with an empty list. A refused, failed or malformed response, or a used-up
request limit, is ``ok=False`` with the reason and no devices.

**Input:** `FdaDeviceClearancesInput`

| Field | Type | Default | Description |
| --- | --- | --- | --- |
| `company_name` | `str` | required | The company's name, as the FDA is likely to list it. |
| `state` | `str \| None` | `None` | Two-letter US state code, such as CA. |
| `city` | `str \| None` | `None` | The company's city, to help pick the right one. |
| `max_devices` | `int` (>= 1) | `50` | The most devices to return, newest first. |

**Output:** `FdaDeviceClearancesOutput`, in `Result.output`, next to the standard `Result.metrics`

| Field | Type | Default | Description |
| --- | --- | --- | --- |
| `ok` | `bool` | required | False when openFDA could not be searched or read. |
| `failure` | `str \| None` | `None` | Why it failed; None when ok. |
| `devices` | `list[Device]` | `[]` | Matching devices, newest first. |
| `total_found` | `int` | `0` | Matching devices before max_devices. |

<!-- interface:end -->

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

## Dependencies

- **Install:** `uv sync --extra fda`
- **Packages:** `httpx`, `pydantic`
- **Components:** none
- **Env vars and services:** [openFDA](https://open.fda.gov/apis/device/). It needs no key.
  `OPENFDA_API_KEY` is optional and raises the daily limit. The component doesn't read `.env`, so
  load it into the environment first.

### Tests

**During development, the only live lookups of this component are for the 8 cases in
[`tests/cases.json`](tests/cases.json).** Never run it on other companies, larger lists or a
workflow's real data. Unit tests use saved responses for those cases, without contact names, and
hand-written records, and need no network.

```bash
uv run pytest -m integration components/fda_device_clearances                # all 8, live
uv run pytest -m integration components/fda_device_clearances -k "live[eko]"  # one
```

## Example

```python
from components.fda_device_clearances import FdaDeviceClearancesInput, fda_device_clearances

result = fda_device_clearances(FdaDeviceClearancesInput(company_name="Viz.ai"))

if not result.output.ok:
    print(result.output.failure)
for device in result.output.devices:
    print(device.decision_date, device.fda_number, device.device_name, device.match_confidence)
```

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
