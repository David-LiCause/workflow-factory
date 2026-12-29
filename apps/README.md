# apps

The workflow-factory app: a web UI, read-only except for the Run tests button, with three tabs: **Workflows** (each workflow's
results), **Components** (the component catalog and its evals) and **Clients** (the client catalog).

```
api/   # FastAPI, uv workspace member (workflow-factory-api)
web/   # React + Vite + TypeScript + Tailwind, Tremor components; Node project, not a uv member
```

```bash
npm --prefix apps/web install   # once
make app                        # API on :8000, web on http://127.0.0.1:5173 (proxies /api)
uv run pytest apps/api          # API tests
npm --prefix apps/web run build # typecheck + build
```

## What's built

- **Workflows tab:** pick a workflow (order follows `graphs` in `langgraph.json`) to see its
  description and four tabs: **Docs** (its README from Workflow steps on, with the graph drawn), and **Test coverage**,
  and **Evals** and **Cost metrics**, which are placeholders for now.
- **Components tab:** pick a component to see its description and four tabs: **Docs** (from its
  README), **Test coverage**, and **Evals** and **Cost metrics**, which are placeholders for now.
- **Clients tab:** pick a client to see its description and two tabs: **Docs** (from its README) and
  **Test coverage**. Clients have no evals or cost metrics: those belong to
  the components that use them.
- **Test coverage:** coverage and passed and failed unit tests, from the latest run on `main`, in
  Supabase (needs `METRICS_DATABASE_URL` in `.env`; without it, your latest local `make coverage`).
  **Run tests** starts a GitHub Actions job (`metrics.yml`) that tests that one client, component or
  workflow on `main` (for a workflow, also the components and clients it uses) and saves the results, and the page updates when it finishes. It uses your `gh`
  sign-in, or `GITHUB_TOKEN`. It works only when `ALLOW_TEST_RUNS=1`, which `make app` sets; a hosted
  app needs a login first.
- **API:** routes for all tabs (see Contracts), with pytest tests against temp SQLite
  files.

## Planned (not built yet)

| Feature | Needs |
| --- | --- |
| **Component evals** | A store for eval results: evals exist (`make evals`), but only print their scores. The Evals view and route are already in place and show "Not built yet" |
| **Runs** | A record of workflow runs, read from the local LangGraph server (`langgraph dev`). To decide: what a run shows (status, timing, node-by-node state, errors, rows written) and how to include runs started from the CLI, which bypass the server |
| **Software factory** | Once that pattern exists: contributions to the repo, with what was done, what was tested and which workflow produced it |
| **Drag-and-drop builder** | A React Flow canvas of components that generates a LangGraph graph |

## Follow-ups

- Check the pages in a browser: charts, Mermaid graphs and Markdown haven't been checked visually.
- Confirm each workflow's dashboard charts (they use the plan's starting proposal).
- Move the two Markdown renderers (`web/src/pages/{workflows,components}/Markdown.tsx`) into one
  shared component.
- Lazy-load mermaid and recharts to shrink the ~900 kB main bundle.

## Contracts

Every route has a response model in `api/src/workflow_factory_api/contracts/`, mirrored as
TypeScript types (with TanStack Query hooks) in `web/src/api/`. Change both sides together.

| Route | Response |
| --- | --- |
| `GET /api/health` | `{"status": "ok"}` |
| `GET /api/workflows` | `WorkflowSummary[]` |
| `GET /api/workflows/{id}` | `WorkflowDetail` |
| `GET /api/workflows/{id}/tables/{table}?page&page_size&search` | `TableRows` |
| `GET /api/workflows/{id}/dashboard` | `Dashboard` |
| `GET /api/components` | `CatalogSummary[]` |
| `GET /api/components/{name}` | `CatalogDetail` |
| `GET /api/components/{name}/evals` | `ComponentEvals` (`status: "not_built"` until evals exist) |
| `GET /api/clients` | `CatalogSummary[]` |
| `GET /api/clients/{name}` | `CatalogDetail` |
| `GET /api/coverage/{kind}/{name}` | `CoverageReport` |
| `POST /api/coverage/{kind}/{name}/runs` | `TestRun`: starts the tests on GitHub Actions |
| `GET /api/coverage/{kind}/{name}/runs/latest` | `TestRun`, or null |

## File ownership

Each tab is built by one stream; it edits only its own files. Shared files change only by
agreement.

| Owner | Files |
| --- | --- |
| Workflows | `api/src/workflow_factory_api/{contracts,routes}/workflows.py`, `api/src/workflow_factory_api/workflows/` (new modules), `api/tests/test_workflows*.py`, `web/src/api/workflows.ts`, `web/src/pages/workflows/` |
| Components | `api/src/workflow_factory_api/{contracts,routes}/components.py`, `api/tests/test_components*.py`, `web/src/api/components.ts`, `web/src/pages/components/` |
| Clients | `api/src/workflow_factory_api/routes/clients.py`, `api/tests/test_clients.py`, `web/src/api/clients.ts`, `web/src/pages/clients/` |
| Shared | `api/src/workflow_factory_api/main.py` (router registration), `api/src/workflow_factory_api/{contracts,routes}/coverage.py`, `web/src/api/coverage.ts`, `web/src/components/CoverageView.tsx`, `api/src/workflow_factory_api/github.py`, `api/src/workflow_factory_api/catalog.py`, `api/src/workflow_factory_api/contracts/catalog.py`, `web/src/api/catalog.ts`, `api/tests/test_health.py`, `api/pyproject.toml`, `web/src/App.tsx` (routes), `web/src/main.tsx`, `web/src/components/layout/`, `web/src/components/NotBuilt.tsx`, `web/src/components/tremor/`, `web/src/lib/`, `web/package.json`, `Makefile`, root `pyproject.toml` |

- Tremor components are copied from [tremor.so](https://tremor.so) into `web/src/components/tremor/`
  (they import `cx` from `@/lib/utils`). A stream may add new ones there; don't edit existing ones.
- `api/pyproject.toml` and `web/package.json` are shared: add dependencies with `uv add --package
  workflow-factory-api` / `npm --prefix apps/web install`, and expect to resolve lockfile conflicts at
  merge.
- Use `NotBuilt` for any view whose backend doesn't exist yet.
