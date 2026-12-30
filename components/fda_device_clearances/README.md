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

<!-- interface:start (generated: standards/conformance-tests/component_interface.py) -->

## Inputs

| Field | Type | Default | Description |
| --- | --- | --- | --- |
| `company_name` | text | required | The company's name, as the FDA is likely to list it. |
| `state` | text | optional | Two-letter US state code, such as CA. |
| `city` | text | optional | The company's city, to help pick the right one. |
| `max_devices` | number | `50` | The most devices to return, newest first. |

## Outputs

| Field | Type | Description |
| --- | --- | --- |
| `ok` | true/false | False when openFDA could not be searched or read. |
| `failure` | text or none | Why it failed; None when ok. |
| `devices` | list of `Device` | Matching devices, newest first. |
| `total_found` | number | Matching devices before max_devices. |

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
from components.fda_device_clearances import FdaDeviceClearancesInput, fda_device_clearances

result = fda_device_clearances(FdaDeviceClearancesInput(company_name="Viz.ai"))

if not result.output.ok:
    print(result.output.failure)
for device in result.output.devices:
    print(device.decision_date, device.fda_number, device.device_name, device.match_confidence)
```

## Integration tests

These run against an evaluation dataset of companies with known FDA devices:
[`tests/cases.json`](tests/cases.json), with 27 lookups of 26 companies. Four of the companies have
no devices of their own. Newer devices than the known ones don't fail a test.

- **Finds the right devices:** looks up companies with known FDA devices. Passes when the expected
  devices are returned with medium or high confidence.
- **Leaves out other companies:** looks up companies whose names are similar to others. Passes when the
  other companies are dropped or marked low confidence.

## Evals

**Not applicable:** no AI model produces the output.

## Cost metrics

**Not applicable:** openFDA is free. Without a key, it allows 1,000 requests a day, and each lookup
uses at least 2.

## Limitations

- A match can be another company with a similar name. Check `match_confidence` before using it.
- No result doesn't prove that a company has no clearance.
- Devices may be listed under a parent or former name, which this doesn't find.
- openFDA data isn't validated, and isn't for making decisions about medical care.
- Spacing can hide a match: "HeartFlow" finds "Heart Flow", but "Heart Flow" doesn't find
  "HeartFlow".
- A name with an apostrophe may be missed.
- Humanitarian device exemptions, listed with the PMAs, are reported as `pma`.
- Drugs, recalls, adverse events and devices that need no clearance aren't covered.
