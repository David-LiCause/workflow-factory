.PHONY: studio notebook app conformance-test interface coverage evals integration-test run-workflow \
	security python-security workflow-security package-audit secret-scan install-hooks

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

# Security. Ordinary scanners that pass or fail: no AI, and no login needed. Exceptions go only in
# pyproject.toml, .github/zizmor.yml and .gitleaks.toml: a comment in the code can't add one.

security: python-security workflow-security package-audit secret-scan ## Scan for security problems. Add -k to see every failure

python-security:
	uv run ruff check . --config pyproject.toml --select S --ignore S603,S607 --ignore-noqa

workflow-security:
	uv run zizmor --offline --min-severity medium --no-progress --quiet .

# Only when a lock file differs from main, so that a newly reported flaw doesn't block other work. On
# main itself, when the last merge changed one.
package-audit:
	@base=$$(git merge-base origin/main HEAD); \
	if [ "$$base" = "$$(git rev-parse HEAD)" ]; then base=HEAD^1; fi; \
	if git diff --quiet "$$base" -- uv.lock apps/web/package-lock.json; then \
		echo "No lock file changed, so there are no packages to audit."; exit 0; \
	fi; \
	failed=0; \
	uv audit --frozen --preview-features audit-command || failed=1; \
	npm --prefix apps/web audit --package-lock-only --audit-level=moderate || failed=1; \
	exit $$failed

# Every commit on this branch and before it. The pre-commit hook scans each new one before it's made.
secret-scan:
	@PATH="$$PATH:$$HOME/.local/bin"; \
	command -v gitleaks >/dev/null || { echo "Install gitleaks: brew install gitleaks" >&2; exit 1; }; \
	gitleaks git --config .gitleaks.toml --ignore-gitleaks-allow --gitleaks-ignore-path /dev/null \
		--redact --verbose --no-banner --log-opts=HEAD .

install-hooks: ## Once per clone: scan every commit for secrets before it's made. Needs gitleaks
	git config core.hooksPath .github/hooks

interface: ## Write the generated parts of every client, component and workflow's docs
	uv run python standards/conformance-tests/client_interface.py
	uv run python standards/conformance-tests/component_interface.py
	uv run python standards/conformance-tests/workflow_interface.py

coverage: ## Run the unit tests and save the results and coverage of each client, component and workflow, or of one: make coverage name=llm
	@uv run python -m utils.run_coverage "$(name)"

# These three call real, often paid services, so they only run by hand. They save their results.
evals: ## Run the evals of one component or workflow: make evals name=web_research
	@uv run --with pydantic-evals python -m utils.run_evals "$(name)"

integration-test: ## Run the integration tests of one client, component or workflow: make integration-test name=database
	@uv run python -m utils.run_integration "$(name)"

run-workflow: ## Run a whole workflow once with its default settings, in temporary storage and with no email: make run-workflow name=irl-events-digest
	@uv run python -m utils.run_workflow "$(name)"
