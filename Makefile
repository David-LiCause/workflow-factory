.PHONY: studio notebook app conformance-test interface coverage evals integration-test run-workflow

# API on :8000 (run from the workspace root, so workflow data paths resolve) and the web app on
# :5173, which proxies /api to it. Ctrl-C stops both. First time: npm --prefix apps/web install
app: ## Start the workflow-factory app (http://127.0.0.1:5173)
	@trap 'kill 0' EXIT; \
	ALLOW_TEST_RUNS=1 uv run $(if $(wildcard .env),--env-file .env) fastapi dev apps/api/src/workflow_factory_api/main.py --port 8000 & \
	npm --prefix apps/web run dev & \
	wait

# --allow-blocking: scraping nodes run the browser (Crawl4AI) in its own event loop, and
# Crawl4AI does blocking file I/O there, which the dev server's checker would reject.
studio: ## Start LangGraph Studio for the graphs in langgraph.json (http://127.0.0.1:2024)
	uv run langgraph dev --allow-blocking

notebook: ## Open the marimo notebook for querying every workflow's data (dev/notebooks/explore.py)
	uv run marimo edit dev/notebooks/explore.py

conformance-test: ## Check every component, client and workflow against the standards (standards/conformance-tests)
	uv run pytest standards/conformance-tests -q --tb=line

interface: ## Write the generated parts of every client, component and workflow's docs
	uv run python standards/conformance-tests/client_interface.py
	uv run python standards/conformance-tests/component_interface.py
	uv run python standards/conformance-tests/workflow_interface.py

coverage: ## Run the unit tests and save the results and coverage of each client, component and workflow, or of one: make coverage name=llm
	@uv run python -m tests.run_coverage "$(name)"

# These three call real, often paid services, so they only run by hand. They save their results.
evals: ## Run the evals of one component or workflow: make evals name=web_research
	@uv run --with pydantic-evals python -m evals.run_evals "$(name)"

integration-test: ## Run the integration tests of one client, component or workflow: make integration-test name=database
	@uv run python -m tests.run_integration "$(name)"

run-workflow: ## Run a whole workflow once with its default settings, in temporary storage and with no email: make run-workflow name=irl-events-digest
	@uv run python -m metrics.run_workflow "$(name)"
