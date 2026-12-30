---
requires_integration_tests: true  # talks to an API, website or database
requires_evals: true  # an AI model produces the output
---

# text_to_structured_data

## Description

Turn Markdown or plain text into validated Pydantic rows using an LLM. Works for any text and any
row model. Rows that fail validation or have low confidence come back in `rejected` with the
reason, not silently dropped. Rules are in [SPEC.md](SPEC.md).

## Use cases

- Turn scraped pages, abstracts or notes into typed rows (companies, events, paper findings) defined
  by a Pydantic model.
- Keep rows that fail validation or have low confidence, with the reason, so they can go to a review
  queue instead of being lost.

<!-- interface:start (generated: standards/conformance-tests/component_interface.py) -->

## Inputs

| Field | Type | Default | Description |
| --- | --- | --- | --- |
| `text` | text | required | Markdown or plain text to extract rows from. |
| `instructions` | text | optional | Extra guidance for the LLM: what counts as a row, how to fill fields. |
| `min_confidence` | number | `0.5` | Rows the LLM is less confident in than this are rejected. |
| `max_chunk_chars` | number | `8000` | Long text is split on heading and paragraph boundaries into chunks of at most this many characters, one LLM call each. |
| `cache_dir` | file path | optional | Cache the LLM's output here as JSON; a repeat call on the same text, row model, instructions and model makes no LLM call. |
| `row_model` | a Pydantic model class | required | What one row looks like. Every field needs a description, which tells the LLM what to put in it. |
| `llm` | `LLM` | required | The LLM client to use. |

## Outputs

| Field | Type | Description |
| --- | --- | --- |
| `rows` | list of `ExtractedRow` | Rows that passed validation with enough confidence, in text order. |
| `rejected` | list of `RejectedRow` | Rows that failed validation or had too little confidence, with the reason. |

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
from pydantic import BaseModel, Field

from clients.llm import LLM
from components.text_to_structured_data import (
    TextToStructuredDataInput,
    text_to_structured_data,
)


class Company(BaseModel):
    name: str = Field(description="Company name as written in the text.")
    hq: str | None = Field(None, description="City where the company is headquartered.")
    raised_usd: int | None = Field(
        None, description="Total funding raised, in whole US dollars (e.g. $12M -> 12000000)."
    )


report = "| Company | HQ | Raised |\n| --- | --- | --- |\n| Acme Health | Boston | $12M |"
result = text_to_structured_data(
    TextToStructuredDataInput(text=report, cache_dir=".cache/extract"),
    row_model=Company,
    llm=LLM(),
)

for item in result.output.rows:
    print(item.row.name, item.extraction_confidence)
for bad in result.output.rejected:
    print("rejected:", bad.raw, bad.reason)
result.metrics.llm_calls  # 1
```

## Integration tests

- **Runs with a real LLM:** gives it a short table of 3 companies. Passes when exactly those 3 are
  returned.

## Evals

21 real articles with known answers, 64 rows in total: NASA award news, US Department of Justice
settlement news, and Wikinews articles about company deals. Four have no rows to find, only
lookalikes such as merger talks. The articles are in [`evals/cases/`](evals/cases/), and their
answers, sources and licences in [`evals/articles.py`](evals/articles.py).

| Metric | What it measures | Target |
| --- | --- | --- |
| `RowsFound` | Share of the rows in the article that it found | 95% |
| `NoExtraRows` | Share of the rows it returned that are really in the article | 95% |
| `DetailsCorrect` | Share of details, such as a funding amount, that are right in the rows it found | 95% |
| `duration_s` | Time per article, in seconds | TBD |

How a row is scored ([`evals/scoring.py`](evals/scoring.py)):

- **Matching:** a returned row matches an expected one when the names are the same, ignoring case,
  punctuation and endings such as "Inc.". A duplicate counts as an extra row.
- **Details:** amounts must be right to the nearest dollar, and dates to the day. If the article
  doesn't give a detail, it must be empty.
- **Articles with no rows:** only `NoExtraRows` is scored: 100% if nothing is returned, 0% if
  anything is.
- **Averages:** each score is worked out per article, then averaged over the articles it applies to.

## Cost metrics

Each article is read by a paid AI model. Measured on the 21 articles in the evals.

| Metric | What it measures | Target |
| --- | --- | --- |
| `cost_usd` | Cost per article, in USD | TBD |

## Limitations

- Confidence is the LLM's own estimate, so a confident row can still be wrong.
- An LLM error fails the whole call, with no partial rows.
- `cost_usd` is an estimate.
