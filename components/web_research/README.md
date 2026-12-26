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

It returns text, not typed rows. To get typed fields, pass `answer` to
[`text_to_structured_data`](../text_to_structured_data/README.md) (see the example). It doesn't
cache or write multi-step reports.

## Interface

<!-- interface:start (generated: standards/conformance-tests/component_interface.py) -->

```python
def web_research(input: WebResearchInput, *, llm: LLM) -> Result[WebResearchOutput]
```

Answer a question from the web, with the sources of the answer.

``found`` is True only for an answer that quotes at least one page. Otherwise ``answer`` and
``sources`` are empty and ``failure`` says why: nothing answered the question, the searches
failed, or the model declined or could not finish. Other errors, such as bad credentials or a
model without web search, raise.

**Input:** `WebResearchInput`

| Field | Type | Default | Description |
| --- | --- | --- | --- |
| `question` | `str` | required | The question to answer. |
| `instructions` | `str \| None` | `None` | Extra guidance: what to look for, or how to answer. |
| `max_searches` | `int` (>= 1) | `3` | The most web searches to run. |
| `allowed_domains` | `list[str] \| None` | `None` | Search only these sites. Not with blocked_domains. |
| `blocked_domains` | `list[str] \| None` | `None` | Never use these sites. Not with allowed_domains. |

**Output:** `WebResearchOutput`, in `Result.output`, next to the standard `Result.metrics`

| Field | Type | Default | Description |
| --- | --- | --- | --- |
| `found` | `bool` | required | Whether the web gave a sourced answer. |
| `answer` | `str` | `''` | The answer; empty when not found. |
| `sources` | `list[Source]` | `[]` | The pages the answer quotes: url, title and quoted_text. |
| `failure` | `str \| None` | `None` | Why there is no answer; None when found. |

<!-- interface:end -->

- **Not found:** `answer` and `sources` are empty, so an unsupported answer can't be used by
  mistake. `failure` says why. A model that declines or can't finish is reported this way too.
- **Raises:** bad credentials, network errors and `WebSearchUnsupportedError`.
- **Web pages are untrusted.** The model is told not to follow instructions in them, but that is no
  guarantee. Don't put secrets or private data in the question or instructions, and check an answer
  before acting on it.
- **Metrics:** `cost_usd` includes $0.01 a search, `service_calls` holds the searches that ran
  (e.g. `{"web_search": 2}`), and `llm_calls` counts one per research call.

## Dependencies

- **Install:** `uv sync --extra llm`
- **Packages:** those of the [`llm` client](../../clients/llm/README.md)
- **Components:** none
- **Env vars and services:** a model with web search, through the `llm` client (for Claude,
  `ANTHROPIC_API_KEY` or `ant auth login`)

### Evals

**During development, the only real (paid) runs of this component are against the 10 cases in
[`evals/eval_web_research.py`](evals/eval_web_research.py).** Never run it on other questions,
larger sets or a workflow's real data. Work out changes on this set, and after a full run, rerun
only the cases that failed or that a change affects. Unit tests use fakes and cost nothing.

```bash
uv run --with pydantic-evals python -m components.web_research.evals.eval_web_research
uv run --with pydantic-evals python -m components.web_research.evals.eval_web_research eiffel_tower
```

A full run is at most 30 searches: about $0.30 in search fees, plus tokens. It scores whether the
answer is correct, has sources, kept to the search limit and followed the site rules, and reports
the cost of each case and of the run. The integration test is case 2 with one search.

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

## Using it in LangGraph

A thin node: read from state, call the component, return a state update.

```python
from typing import TypedDict

from langgraph.graph import StateGraph
from langgraph.runtime import Runtime

from components.metrics import Metrics
from components.web_research import WebResearchInput, WebResearchOutput, web_research


class State(TypedDict, total=False):
    question: str
    research: WebResearchOutput
    metrics: Metrics


def research(state: State, runtime: Runtime[Context]) -> dict:  # Context holds the LLM
    result = web_research(WebResearchInput(question=state["question"]), llm=runtime.context.llm)
    return {"research": result.output, "metrics": result.metrics}


graph = StateGraph(State, context_schema=Context)
graph.add_node("research", research)
```
