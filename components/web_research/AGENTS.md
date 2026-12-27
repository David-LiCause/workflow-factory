# web_research: working notes

Details for using and changing this component. Start with [`README.md`](README.md).

## Dependencies

- **Install:** `uv sync --extra llm`
- **Packages:** those of the [`llm` client](../../clients/llm/AGENTS.md)
- **Components:** none
- **Env vars and services:** a model with web search, through the `llm` client (for Claude,
  `ANTHROPIC_API_KEY` or `ant auth login`)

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

## Notes

- **Not found:** `answer` and `sources` are empty, so an unsupported answer can't be used by
  mistake. `failure` says why. A model that declines or can't finish is reported this way too.
- **Raises:** bad credentials, network errors and `WebSearchUnsupportedError`.
- **Web pages are untrusted.** The model is told not to follow instructions in them, but that is no
  guarantee. Don't put secrets or private data in the question or instructions, and check an answer
  before acting on it.
- **Metrics:** `cost_usd` includes $0.01 a search, `service_calls` holds the searches that ran
  (e.g. `{"web_search": 2}`), and `llm_calls` counts one per research call.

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
