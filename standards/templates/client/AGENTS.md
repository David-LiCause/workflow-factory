# Client template

Starter files for a new client. Everything for one client lives in one
folder: code, README and tests. The folder goes in
`clients/`. See [`../../docs/client.md`](../../docs/client.md).

```
{{name}}/
  __init__.py.jinja   # public API: the client class, plus any models and errors, in __all__
  {{name}}.py.jinja   # the client class: constructor (configuration) + public methods
  README.md.jinja     # for people: header + the sections below
  AGENTS.md.jinja     # for agents: dependencies, LangGraph usage, notes, Python reference
  tests/
    unit/
      test_{{name}}.py.jinja        # unit tests: always
    integration/
      test_{{name}}_live.py.jinja   # only when requires_integration_tests: true
```

Clients have no evals: evals belong to the components that use them.

The client `README.md` has a header and these sections:

| Section | Holds |
| --- | --- |
| Header | `requires_integration_tests`: whether integration tests apply |
| Description | 2–3 sentences: what it connects to and why |
| Use cases | When to reach for it |
| Class | Generated from the code between markers: how to create it, its parameters, and a row per method |
| Example | Minimal usage |
| Integration tests | The 1–3 checks that matter most, or `**Not applicable:** <reason>` |
| Limitations | Short bullets: gaps and failure modes a user of the client should know |

Anything else goes in the client's `AGENTS.md`:

| Section | Holds |
| --- | --- |
| Dependencies | Extra to install, its packages, env vars and services |
| Using it in LangGraph | Built once on `Context`, used by a node through `runtime.context` |
| Notes | Behavior, tests and costs to know before changing it |
| Reference | Generated: Python signatures, exported models and errors |

## Using it

1. Copy `{{name}}/` into `clients/`.
2. Replace the placeholders in file names and contents, and drop the `.jinja` suffix.
3. Fill in every `TODO`. Give the class and every public method a docstring, and describe
   each constructor parameter under `Args:`.
4. Keep `tests/integration/` only when `requires_integration_tests: true`.
5. Generate the README's Class section, and the reference in `AGENTS.md`:
   `uv run python standards/conformance-tests/client_interface.py`.
6. Run `make conformance-test`.

| Placeholder | Meaning | Example |
| --- | --- | --- |
| `{{name}}` | Client name, snake_case; also the folder and module name | `database` |
| `{{Name}}` | The client class: the name in PascalCase (acronyms in capitals) | `Database`, `LLM` |
| `{{description}}` | 2–3 sentence description | `Store and read Pydantic rows in a SQL database. SQLite locally, Postgres in production.` |
| `{{requires_integration_tests}}` | Talks to an API, website or database (`true` / `false`) | `true` |

Placeholders use Jinja syntax and files carry the `.jinja` suffix, as in the component template.
