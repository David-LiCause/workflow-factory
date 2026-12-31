# Components

A component is a reusable piece of plain Python in `components/` that workflow nodes
call. New components start from the template in
[`../templates/component/`](../templates/component/).

## Rules

- **Plain Python.** Components never import `langgraph`. A workflow node is a thin wrapper that
  reads state, calls the component and returns a state update.
- **Public API in `__init__.py`.** Everything callers use is exported there and listed in
  `__all__`.
- **One folder per component.** Code, README, tests and evals live together.
- **One entry point.** Each component does one operation, through one public function. See
  [Interface](#interface).
- **Resources are clients, not components.** Anything that holds state across calls (an LLM, a
  database connection, a browser) is a client in `clients/`: built once by the
  workflow and passed in. See
  [`client.md`](client.md).

## Interface

The interface is defined once, in code: the entry point's signature and its two models. Nothing
else defines it. The README's Inputs and Outputs sections are generated from it.

```python
# text_to_structured_data/component_signature.py
class TextToStructuredDataInput(BaseModel):
    text: str = Field(description="Markdown or plain text to extract rows from.")
    min_confidence: float = Field(0.5, ge=0, le=1, description="Rows below this are rejected.")


class TextToStructuredDataOutput(BaseModel):
    rows: list[Row] = Field(description="Accepted rows, in text order.")


# text_to_structured_data/text_to_structured_data.py
def text_to_structured_data(
    input: TextToStructuredDataInput, *, llm: LLM
) -> Result[TextToStructuredDataOutput]:
    """Turn text into validated rows using an LLM.

    Args:
        llm: The LLM client to use.
    """
```

- **One function in `__all__`.** The other exports are Pydantic models and exceptions only. A
  component that needs several operations is several components.
- **Named the same as the component.** The `web_scraper` component's function is
  `web_scraper()`, and its models are `WebScraperInput` and `WebScraperOutput`. Workflows and
  LangGraph nodes call it by that one name.
- **Sync, with a docstring.** Its `Args:` section describes each keyword-only parameter.
- **First parameter: the input**, a Pydantic model of plain data. It must have a JSON schema, so it
  can be a cache key, a tool schema and an eval case.
- **Other parameters are keyword-only and typed**: clients (`llm: LLM`) and other objects that
  aren't data, such as a model class. Workflows pass real clients; tests pass fakes.
- **Returns `Result[Output]`** from `components.metrics`: the output (a Pydantic model of plain
  data) plus `Metrics`.
- **Every field of the input and output models has a description.**
- **Errors:** expected failures (a rejected row, a blocked page) are part of the output. Unexpected
  ones raise.

Generate the README's Inputs and Outputs between its markers. Each is a table of fields:
name, type in plain words, default (inputs only) and description. Outputs ends with a table of the
metrics, which are the same for every component:

```bash
uv run python standards/conformance-tests/component_interface.py
```

The conformance tests fail when it is out of date.

## Metrics

Every component call returns the same `Metrics`, so cost and efficiency can be compared and
totalled across components and workflow runs:

| Field | Meaning |
| --- | --- |
| `cost_usd` | Total cost of all services called, in USD |
| `duration_s` | Wall-clock time of the call, in seconds |
| `llm_calls` | Number of LLM requests |
| `input_tokens`, `output_tokens` | LLM tokens, all calls |
| `service_calls` | Requests per outside service, e.g. `{"brightdata": 3}` |

Every field is always reported. A field that doesn't apply is zero: a component that calls no
paid service reports `cost_usd=0.0`.

## Layout

```
components/<name>/
  __init__.py             # public API
  component_signature.py  # input and output types (Pydantic)
  <name>.py               # the entry point
  README.md               # for people: header + sections below
  AGENTS.md               # for agents: dependencies, LangGraph usage, notes
  tests/
    unit/                 # always
    integration/          # only when requires_integration_tests: true
  evals/                  # only when requires_evals: true
```

### Splitting a large component

When a component's logic is too large for `<name>.py`, split it by responsibility:

```
web_scraper/
  __init__.py
  component_signature.py
  web_scraper.py          # entry point: thin, calls the modules below
  validation.py           # one module per job
  errors.py
  backends/               # a subfolder once several modules belong together
    crawl4ai.py
    brightdata.py
```

- **Flat first.** Add modules next to `<name>.py`, each named for its job (`validation.py`,
  `chunking.py`). Not `utils.py` or `helpers.py`.
- **Subfolder when a group forms.** When several modules are parts or variants of one thing, move
  them into a subfolder named for it (`backends/`).
- **The entry point stays thin.** `<name>.py` calls into the other modules, so the main flow reads
  in one place.
- **`__all__` is the boundary.** Every other module is internal. Code outside the component imports
  only from the package (`components.<name>`).

## README

The README header says which test types apply:

```yaml
---
requires_integration_tests: true   # talks to an API, website or database
requires_evals: false              # an AI model produces the output
---
```

Sections, in order: **Description** (2–3 sentences), **Use cases**, **Inputs** and **Outputs**
(generated, between markers), **Example**, **Integration tests**, **Evals**, **Cost metrics**,
**Limitations** (short bullets: gaps and failure modes a user of the output should know).

**Integration tests** lists the 1–3 checks that matter most: the ones that would make the component
useless if they failed. Write each as `- **<What must work>:** <what the test does, and when it
passes>.` Edge cases stay in the test code. If it uses no outside service, write
`**Not applicable:** <reason>`.

**Evals** and **Cost metrics** each start with one or two sentences, then a table of metric, what it
measures and target. The web app shows the first two sentences above the results.

- **Evals:** say what the test data is and how big. Name each metric after its evaluator in `evals/`.
  Time per run (`duration_s`) goes here.
- **Cost metrics:** say what costs money and what the cost was measured on. This table holds only
  cost. Name each metric after its `Metrics` field, and describe it as `Cost per <unit>, in USD`, such
  as page or article, not run.
- **Target:** a number, or "TBD" if it's not set yet. A cost that is only reported can say "None".

Never leave out a section that doesn't apply. Replace its content with one line, so a reader can tell
it was a decision: `**Not applicable:** <reason>`. Evals don't apply when no AI model produces the
output. Cost metrics don't apply when it calls no paid service. If the service costs nothing, say
"free" in the reason: the web app then shows "Free".

Keep the README to these sections. Everything else goes in the component's `AGENTS.md`, whose
sections are, in order: **Dependencies**, **Using it in LangGraph**, **Notes** (behavior, tests and
costs to know before changing it).

## Dependencies

- Third-party packages go in an optional extra in the root `pyproject.toml`.
  Workflows install the extras they need, e.g. `workflow-factory[db,llm]`.
- Import optional packages inside the component, and raise `ImportError` naming the extra to
  install if missing.
- The Dependencies section of `AGENTS.md` lists the extra, its packages, other components used, and env
  vars or services needed.

## Tests and evals

See [`testing.md`](testing.md) for when each type applies and the rules for each.
