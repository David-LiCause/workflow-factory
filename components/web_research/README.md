---
requires_integration_tests: true  # talks to an API, website or database
requires_evals: true  # an AI model produces the output
---

# web_research

## Description

Answer a question from the web and say where the answer came from. It works on any subject, and
returns `found=False` with the reason when the web gives no sourced answer.

## Use cases

- Look up a fact a workflow needs, with a source to check it against.
- Fill in or verify a detail about a row, such as when something opened.
- Search one site only, or leave a site out.

<!-- interface:start (generated: standards/conformance-tests/component_interface.py) -->

## Inputs

| Field | Type | Default | Description |
| --- | --- | --- | --- |
| `question` | text | required | The question to answer. |
| `instructions` | text | optional | Extra guidance: what to look for, or how to answer. |
| `max_searches` | number | `3` | The most web searches to run. |
| `allowed_domains` | list of text | optional | Search only these sites. Not with blocked_domains. |
| `blocked_domains` | list of text | optional | Never use these sites. Not with allowed_domains. |
| `llm` | `LLM` | required | The LLM client to use. Its model must support web search. |

## Outputs

| Field | Type | Description |
| --- | --- | --- |
| `found` | true/false | Whether the web gave a sourced answer. |
| `answer` | text | The answer; empty when not found. |
| `sources` | list of `Source` | The pages the answer quotes or links: url, title and quoted_text. |
| `failure` | text or none | Why there is no answer; None when found. |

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
from components.web_research import WebResearchInput, web_research

llm = LLM()
result = web_research(
    WebResearchInput(question="What year did the Eiffel Tower open to the public?"), llm=llm
)
result.output.found, result.output.answer, result.output.sources
result.metrics  # cost_usd, service_calls, ...


# Typed fields: extract them from the answer.
class Opening(BaseModel):
    year: int = Field(description="The year it opened to the public.")


if result.output.found:
    rows = text_to_structured_data(
        TextToStructuredDataInput(text=result.output.answer), row_model=Opening, llm=llm
    ).output.rows
```

## Integration tests

- **Runs with a real web search:** asks one simple question. Passes when it returns an answer with a
  source link.

## Evals

Scored on 10 questions with known answers, including one that has no answer.

| Metric | What it measures | Target |
| --- | --- | --- |
| `Correct` | Share of answers with the right facts, or that correctly say nothing was found | 90% |
| `HasSources` | Share of answers that come with a source, or that correctly say nothing was found | 100% |
| `SearchLimitHeld` | Share of questions that stayed within the search limit | 100% |
| `SiteRulesFollowed` | Share of questions that used only allowed websites | 100% |
| `duration_s` | Time per question, in seconds | TBD |

## Cost metrics

Each question calls a paid AI model that searches the web. Measured on the 10 questions in the evals.

| Metric | What it measures | Target |
| --- | --- | --- |
| `cost_usd` | Cost per question, in USD | TBD |

## Limitations

- Returns text, not typed rows. To get typed fields, pass `answer` to `text_to_structured_data`, as in
  the example.
- Web pages are untrusted and can mislead the model. Check an answer before acting on it, and keep
  secrets and private data out of the question and instructions.
- Doesn't cache, so asking again costs again.
- Doesn't write multi-step reports.
