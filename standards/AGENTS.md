# standards

Manually curated patterns for this repo. New work follows them; conformance tests check that it
does. This folder is a protected path: AI builds within these patterns, and any pull request that
changes them waits for manual approval.

```
docs/               # written standards: what each kind of thing must have
templates/          # starter files new work is created from (component/, client/, workflow/)
conformance-tests/  # checks that components, clients and workflows follow the standards:
                    # `make conformance-test`; also generates the parts of their docs that come from code
```

| Doc | Covers |
| --- | --- |
| [`docs/component.md`](docs/component.md) | How components are organized: rules, interface, layout, README, dependencies |
| [`docs/client.md`](docs/client.md) | Clients: shared connections to outside systems (database, storage, LLM): rules, interface, layout, README, tests |
| [`docs/workflow.md`](docs/workflow.md) | Workflows: LangGraph graphs built from components: rules, interface, layout, README and AGENTS.md, tests and evals |
| [`docs/testing.md`](docs/testing.md) | Unit tests, integration tests and evals: when each applies, the rules for each, and how to run them |

| Script | Does |
| --- | --- |
| [`conformance-tests/component_interface.py`](conformance-tests/component_interface.py) | Checks a component's entry point and writes its README Inputs and Outputs: `uv run python standards/conformance-tests/component_interface.py` |
| [`conformance-tests/client_interface.py`](conformance-tests/client_interface.py) | Checks a client's class and writes its README Class section, and its `AGENTS.md` reference: `uv run python standards/conformance-tests/client_interface.py` |
| [`conformance-tests/workflow_interface.py`](conformance-tests/workflow_interface.py) | Checks a workflow project's `Context`, graphs and tables, and writes the graph in its `README.md` and the settings and tables in its `AGENTS.md`: `uv run python standards/conformance-tests/workflow_interface.py`. Set `WORKFLOW_ROOT` to check another repo's workflows ([`docs/workflow.md`](docs/workflow.md)) |
