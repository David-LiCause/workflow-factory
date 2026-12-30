# Workflows

A workflow is a LangGraph graph that calls components to do its work. Workflows live in
`workflows/`, one project folder per topic; a project holds one or more workflows. New projects
start from the template in [`../templates/workflow/`](../templates/workflow/).

## Rules

- **Nodes are thin.** A node reads state, gets clients from `runtime.context`, calls components
  and returns a partial state update. Logic beyond that goes in a plain module next to
  `nodes.py`, or becomes a component.
- **Clients live on `Context`, never in state.** State holds plain data only.
- **Every run reports `errors` and `metrics`.** Expected failures (a page that won't load) go in
  `errors` and the run carries on. Each component call's `Result.metrics` goes in `metrics`.
- **Writes are idempotent.** Tables are upserted by key, so rerunning a day is harmless.
- **Registered.** Every graph is listed in `langgraph.json`, which Studio and the web app read.

## Interface

The interface is defined once, in code. The graph in the project's `README.md`
and the reference in its `AGENTS.md` are generated from it.

| Part | Where | What it is |
| --- | --- | --- |
| Inputs | `Context` in `context.py` | Run settings: plain, JSON-serializable fields, each with a description |
| Graph | `graph` in `<workflow>/graph.py` | The compiled graph, built with `context_schema=Context` |
| Outputs | `TABLES` in `<workflow>/graph.py` | Table name → row model, for every table the workflow writes |

```python
# context.py
class Context(BaseModel):
    storage_root: str = Field(
        default_factory=..., description="Files. Default: $X_STORAGE_ROOT, ..."
    )
    database_url: str = Field(
        default_factory=..., description="Tables. Default: $X_DATABASE_URL, ..."
    )

    @cached_property
    def database(self) -> Database:  # clients: built once per run from the settings
        return Database(self.database_url)


# <workflow>/graph.py
graph = builder.compile()
TABLES: dict[str, type[BaseModel]] = {"events": Event, "review_queue": ReviewItem}
```

- **`Context`** has `storage_root` and `database_url`, each falling back to
  `<PROJECT>_STORAGE_ROOT` / `<PROJECT>_DATABASE_URL`, then to a path under `data/`.
- **Table models** have a docstring that names the key (`Key: ``key``.`), and every field has a
  description.
- **State** is a `TypedDict` of plain data. It always has these two fields:

  ```python
  errors: Annotated[list[str], operator.add]
  metrics: Annotated[list[Metrics], operator.add]  # one per component call
  ```

  Any other field written by nodes that run in parallel needs a reducer too.

Generate both, between their markers:

```bash
uv run python standards/conformance-tests/workflow_interface.py
```

The conformance tests fail when either is out of date.

### Checking another repo's workflows

A repo that includes this one as a Git submodule (for example, a private repo of workflows) can
run the same checks on its own `workflows/` and `langgraph.json`. Set `WORKFLOW_ROOT` to its root
and run the tests from there, so its workflow packages can be imported:

```bash
WORKFLOW_ROOT=. uv run pytest workflow-factory/standards/conformance-tests/test_workflows.py -q
WORKFLOW_ROOT=. uv run python workflow-factory/standards/conformance-tests/workflow_interface.py
```

`workflow-factory/` is the submodule's path. The standards and templates still come from the submodule. `langgraph.json` paths are relative to that repo, so each project is listed as
`./workflows/<project>`, beside any other entries it needs. Left unset, `WORKFLOW_ROOT` is this
repo.

## Layout

```
workflows/<project>/
  README.md                 # for people
  AGENTS.md                 # for agents
  pyproject.toml
  src/<package>/            # <project> in snake_case
    context.py              # Context: inputs, and the clients built from them
    models.py               # row models and table names
    <workflow>/             # one folder per graph
      graph.py              # graph and TABLES
      state.py              # the state TypedDict
      nodes.py              # one function per node
      __main__.py           # run: uv run python -m <package>.<workflow>
      sources.py            # optional: the inputs the graph fans out over (sites, reports)
  tests/
    unit/                   # always
    integration/            # only when requires_integration_tests: true
  evals/                    # only when requires_evals: true; eval_<workflow>.py per workflow
```

Shape the graph for the work, and keep its diagram readable. A few distinct sources can each have a
node, run in parallel, then `merge` and `export`. For many similar items, use one node that fans out
with `Send`, or a loop, rather than a node for each.

## README and AGENTS.md

Each project has two docs, split by reader.

**`README.md`** is for a person reviewing the workflow. Keep it short: what it does, how, and what
comes out. Its title is the project's folder name, exactly (`# healthtech-news-events`); the web app
uses the same name. Sections, in order:

| Section | Holds |
| --- | --- |
| **Description** | 2–3 sentences: what it produces and from what |
| **Workflow steps** | The graph (generated), then a table with a row per node: what it does, the components and clients it uses (linked), and any custom logic |
| **Workflow params** | Only the settings a person would choose to change, with defaults. Leave out plumbing such as `run_date`, `storage_root` and `database_url`. If there are none, say "None." |
| **Workflow output** | The one result the workflow exists to produce: a table, a file or an action such as an email. Leave out by-products such as review queues and snapshots |
| **Integration tests** | The 1–3 checks that matter most: the ones that would make the workflow useless if they failed. Write each as `- **<What must work>:** <what the test does, and when it passes>.` If it uses no outside service, write `**Not applicable:** <reason>` |
| **Evals** | One or two sentences on what the test data is and how big, then a table of metric, what it measures and target. Name each metric after its evaluator in `evals/`. Include time per run (`duration_s`). A target is a number, or "TBD" if it's not set yet. If no AI model produces the output, write only `**Not applicable:** <reason>` |
| **Cost metrics** | One or two sentences on what costs money and what the cost was measured on, then the same table for cost only. Always include `cost_usd`: `Cost per workflow run with the default settings, in USD`. The target can also be "None", for a cost that is only reported. If it calls no paid service, write only `**Not applicable:** <reason>`, and say "free" in the reason if the service costs nothing |
| **Limitations** | Short bullets: gaps and failure modes a reader of the output should know |

The web app shows the first two sentences of Evals and Cost metrics above their results.

One Workflow steps row can cover similar nodes, with a wildcard: `scrape_*`. In a project with several
workflows, give each its own table under the graphs.

**`AGENTS.md`** is for whoever runs or changes the workflow, usually an agent. It starts with a
header that says which test types apply:

```yaml
---
requires_integration_tests: true   # talks to an API, website or database
requires_evals: true               # an AI model produces the output
---
```

| Section | Holds |
| --- | --- |
| **Run** | The run command, and any setup (credentials, browser) |
| **Reruns** | What a second run reuses, repeats or overwrites, and how to force a fresh one |
| **Notes** | What to know before changing it |
| **Reference** | Generated: every setting, and every table's columns |

The conformance tests check the sections, that Evals and Cost metrics start with a description, that
every node has a Workflow steps row, and that every param is a field of `Context`.

## Tests and evals

See [`testing.md`](testing.md) for the rules for each type.

- **Unit tests** run the real graph with fakes: `MockLLM`, a `tmp_path` storage root and a
  SQLite file. Test each node's logic, then one full `graph.invoke`.
- **Integration tests** run one source against the real service.
- **Evals** run the whole graph on saved inputs (page snapshots, report files) and score the
  rows it writes with code checks: expected rows found, no duplicates, fields right. LLM steps
  inside components are scored by the components' own evals.
