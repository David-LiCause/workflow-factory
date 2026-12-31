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

<!-- interface:start (generated: standards/conformance-tests/component_interface.py) -->

## Inputs

| Field | Type | Default | Description |
| --- | --- | --- | --- |
| `company_name` | text | required | The company's name, as it is likely to file. |
| `state` | text | optional | Two-letter state or country code as EDGAR uses it, such as MA. |
| `city` | text | optional | The company's city, to help pick the right one. |
| `max_filings` | number | `10` | The most filings to return, newest first. |

## Outputs

| Field | Type | Description |
| --- | --- | --- |
| `ok` | true/false | False when the SEC could not be searched or read. |
| `failure` | text or none | Why it failed; None when ok. |
| `filings` | list of `Filing` | Matching filings, newest first. |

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
from components.sec_form_d import SecFormDInput, sec_form_d

result = sec_form_d(SecFormDInput(company_name="Cohere Health", city="Boston", state="MA"))

if not result.output.ok:
    print(result.output.failure)
for filing in result.output.filings:
    print(filing.filing_date, filing.total_offering_amount, filing.match_confidence, filing.url)
```

## Integration tests

These run against an evaluation dataset of companies with known Form D filings:
[`tests/cases.json`](tests/cases.json), with 8 companies so far.

- **Finds the right filings:** looks up companies with known Form D filings. Passes when the
  expected filings are returned.
- **Leaves out other companies:** looks up a company whose name is similar to others. Passes when the
  other companies are never marked high confidence, and investment funds are left out.

## Evals

**Not applicable:** no AI model produces the output.

## Cost metrics

**Not applicable:** SEC data is free. Lookups are limited to 5 requests a second.

## Limitations

- A match can be another company with a similar name. Check `match_confidence` before using it.
- Many companies never file, so an empty result doesn't show that a company raised nothing.
- Some file under another legal name (Airtable files as Formagrid), which this doesn't find.
- Form D gives neither the round name nor the investors.
- An offering amount is what the company reported, and an amendment restates an earlier filing, so
  don't add the amounts of different filings together.
- Companies with the same name can't be told apart without `state` or `city`, and a company that
  moved is given lower confidence for its older filings.
- Investment funds are left out.
- A name with more than 1,000 search results fails.
