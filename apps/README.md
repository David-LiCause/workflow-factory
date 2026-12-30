# apps

The workflow-factory app: a web UI, read-only except for the run buttons. One scrolling main page has an
overview and a list of every workflow, component and client; each of those has its own page with its README and results.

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

## Hosting

Vercel hosts the app as one site, set up in `vercel.json` at the repo root:

- **`web`:** the built React app. Paths that aren't files open `index.html`, so links to a page work.
- **`api`:** everything under `/api/`, run from source by `api/vercel_app.py`. Its install leaves out
  `crawl4ai`, because Vercel allows 225 MB when the install command is custom. Files the API doesn't
  read are left out too. Keep `evals/`: the API looks there to choose a component's cost results.

The hosted app is read-only. Its only setting is `METRICS_DATABASE_URL`, with the read-only
`metrics_reader` login and Supabase's transaction pooler (port 6543), which is made for hosted apps.
Never set `ALLOW_TEST_RUNS` or `GITHUB_TOKEN` there.

## What's built

- **Main page (`/`):** the overview (description, graphic, development process, how it works), then
  the lists. The sidebar links to its sections (`/#workflows`),
  with the lists grouped under Library;
  `/workflows`, `/components` and `/clients` redirect to them. In `web/src/pages/home/`,
  `factoryScene.ts` draws the overview's graphic in code (colors: `DESIGN.md`), and `ReviewScope.tsx` redraws the root
  README's human and AI scope graphic: change both together.
- **Detail pages:** each workflow, component and client has its description, then its tabs, in this
  order (`web/src/components/RecordTabs.tsx`). Only tabs that apply to it are shown, and a link to
  one that isn't opens the README. Workflows follow the order of `graphs` in `langgraph.json`.

  | Tab | Shows | Shown when |
  | --- | --- | --- |
  | **README** (default) | The README, without its title, Description and graph, which the page shows elsewhere | Always |
  | **Graph** | The workflow's graph, from its code, or from its README if the code can't be loaded | It is a workflow with a graph |
  | **Evals**, **Cost metrics**, **Integration tests** | Latest results and a run button. Integration tests also show what they check, from the README's `- **Name:** …` list | The README has that section, and it doesn't start with `**Not applicable:**`. Disabled checks, and ones that haven't run yet, still show |
  | **Unit tests** | Latest results, coverage and a run button | Always |

- **Results:** the latest run on `main`, from Supabase (needs `METRICS_DATABASE_URL` in `.env`;
  without it, your latest local run). A workflow's unit tests include the components and clients it
  uses; its other results don't.
- **Evals and Cost metrics:** each metric in the README's table, its latest result and its target. A
  component's cost comes from its evals, or its integration tests if it has none. A workflow's comes
  from a full run with the default settings.
- **Evals text:** the tab shows the first two sentences of the README's Evals section, so start it with
  what the evals run on. Metric names are shown in words: `RowsFound` is "Rows found".
- **Cost metrics text:** the README's Cost metrics section starts with one or two sentences saying what
  is paid for and what it was measured on, which the tab shows. The tab takes the unit from "What it
  measures", so write that as "Cost per <unit>, in USD". It shows the cost of 1 as measured, and
  multiplies it for 10 and 100.
- **Run buttons:** each starts a GitHub Actions job on `main` and updates the page when it finishes:
  `unit-tests.yml`, `integration-tests.yml`, `evals.yml` or `run-workflow.yml`. All but the unit
  tests can cost money, so they ask first. They use your `gh` sign-in, or `GITHUB_TOKEN`, and work only when `ALLOW_TEST_RUNS=1`, which
  `make app` sets; a hosted app needs a login first.
- **API:** routes for all tabs (see Contracts), with pytest tests against temp SQLite
  files.

## Planned (not built yet)

| Feature | Needs |
| --- | --- |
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
| `GET /api/clients` | `CatalogSummary[]` |
| `GET /api/clients/{name}` | `CatalogDetail` |
| `GET /api/coverage/{kind}/{name}` | `CoverageReport` |
| `POST /api/coverage/{kind}/{name}/runs` | `TestRun`: starts the tests on GitHub Actions |
| `GET /api/coverage/{kind}/{name}/runs/latest` | `TestRun`, or null |
| `GET /api/checks/{kind}/{name}/{tab}` | `CheckReport`; `tab` is `integration`, `evals` or `cost` |
| `POST /api/checks/{kind}/{name}/{tab}/runs` | `TestRun`: starts that tab's check on GitHub Actions |
| `GET /api/checks/{kind}/{name}/{tab}/runs/latest` | `TestRun`, or null |

## File ownership

Each tab is built by one stream; it edits only its own files. Shared files change only by
agreement.

| Owner | Files |
| --- | --- |
| Workflows | `api/src/workflow_factory_api/{contracts,routes}/workflows.py`, `api/src/workflow_factory_api/workflows/` (new modules), `api/tests/test_workflows*.py`, `web/src/api/workflows.ts`, `web/src/pages/workflows/` |
| Components | `api/src/workflow_factory_api/routes/components.py`, `api/tests/test_components*.py`, `web/src/api/components.ts`, `web/src/pages/components/` |
| Clients | `api/src/workflow_factory_api/routes/clients.py`, `api/tests/test_clients.py`, `web/src/api/clients.ts`, `web/src/pages/clients/` |
| Shared | `api/src/workflow_factory_api/main.py` (router registration), `api/src/workflow_factory_api/{contracts,routes}/{coverage,checks}.py`, `web/src/api/{coverage,checks}.ts`, `web/src/components/{RecordTabs,CoverageView,CostView,EvalsView,IntegrationView,TestResults,RunControls,RunStatus}.tsx`, `api/src/workflow_factory_api/github.py`, `api/src/workflow_factory_api/catalog.py`, `api/src/workflow_factory_api/contracts/catalog.py`, `web/src/api/catalog.ts`, `api/tests/test_health.py`, `api/pyproject.toml`, `web/src/App.tsx` (routes), `web/src/pages/home/`, `web/src/main.tsx`, `web/src/components/layout/`, `web/src/components/NotBuilt.tsx`, `web/src/components/tremor/`, `web/src/lib/`, `web/package.json`, `Makefile`, root `pyproject.toml` |

- Tremor components are copied from [tremor.so](https://tremor.so) into `web/src/components/tremor/`
  (they import `cx` from `@/lib/utils`). A stream may add new ones there; don't edit existing ones.
- `api/pyproject.toml` and `web/package.json` are shared: add dependencies with `uv add --package
  workflow-factory-api` / `npm --prefix apps/web install`, and expect to resolve lockfile conflicts at
  merge.
- Use `NotBuilt` for any view whose backend doesn't exist yet.
