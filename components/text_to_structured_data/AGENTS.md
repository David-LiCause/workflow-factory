# text_to_structured_data: working notes

Details for using and changing this component. Start with [`README.md`](README.md).

## Dependencies

- **Install:** `uv sync --extra llm`
- **Packages:** `anthropic`, `genai-prices`, `pydantic`, `python-dotenv`
- **Components:** none (uses the `llm` client, `clients.llm`)
- **Env vars and services:** the Claude API. `LLM` reads `ANTHROPIC_API_KEY` from the
  environment or a git-ignored `.env` (copy `.env.example`), or uses an `ant auth login` profile.

## Using it in LangGraph

A thin node: read from state, call the component with the `llm` client from the workflow's
`Context`, and return a state update.

```python
from typing import TypedDict

from langgraph.graph import StateGraph
from langgraph.runtime import Runtime

from components.text_to_structured_data import (
    TextToStructuredDataInput,
    text_to_structured_data,
)
from components.metrics import Metrics


class State(TypedDict, total=False):
    report: str
    companies: list[Company]
    rejected: list[dict]
    extract_metrics: Metrics


def extract_companies(state: State, runtime: Runtime[Context]) -> dict:
    result = text_to_structured_data(
        TextToStructuredDataInput(text=state["report"], cache_dir=".cache/extract"),
        row_model=Company,
        llm=runtime.context.llm,  # built once per run; see the llm client's AGENTS.md
    )
    return {
        "companies": [r.row for r in result.output.rows],
        "rejected": [{"raw": r.raw, "reason": r.reason} for r in result.output.rejected],
        "extract_metrics": result.metrics,
    }


graph = StateGraph(State, context_schema=Context)
graph.add_node("extract_companies", extract_companies)
```

## Notes

`Result.metrics.llm_calls` is the number of chunks sent. `input_tokens`, `output_tokens` and
`cost_usd` are totals over those chunks; the cost is an estimate (see the `llm` client). All four
are 0 on a cache hit.

- Empty text or no rows found gives an empty result.
- A row model field without a description raises `ValueError`. LLM errors propagate.
- The cache key is the text, the row model's schema, the instructions and the model name. The
  cache holds the LLM's raw output, so changing `min_confidence` reuses it. Changing
  `max_chunk_chars` does not invalidate it.
