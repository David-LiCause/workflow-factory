# Testing standards

Clients, components and workflows are checked in three ways: unit tests, integration tests
and evals. Not every category applies to everything. Use the one that matches what the code does.

| | Unit tests | Integration tests | Evals |
| --- | --- | --- | --- |
| **Applies to** | Every client, component and workflow | Code that talks to outside systems | Components and workflows whose output is produced by an AI model |
| **Question** | Is the logic correct? | Does it work with the real service? | Is the output good? |
| **External calls** | Mocked | Real | Real |
| **Result** | Pass/fail | Pass/fail | Scores and cost |
| **Location** (in its folder) | `tests/unit/` | `tests/integration/` | `evals/` |
| **Run** | `uv run pytest` | `make integration-test name=<name>` | `make evals name=<name>` |

Unit tests run in CI on every pull request. Integration tests and evals can cost money, so CI doesn't
run them: whoever makes the change does, as described in
[When to run them](#when-to-run-integration-tests-and-evals).

**Rule of thumb:** everything gets unit tests. Add integration tests if the code leaves the
process (calls a service, website or database). Add evals if an AI model produces the output.

**Agree the measure first.** Every new or changed client, component and workflow has an agreed way to
tell how well it performs, chosen before it's built. The defaults for each type are in
[`measurement.md`](../../.agents/skills/create-prd-and-tdd/references/measurement.md).

## When to run integration tests and evals

Run the smallest check that proves the change works. These rules apply to people and to Claude,
including scheduled runs. Within them, Claude doesn't need to ask first.

| Change | Integration tests | Evals |
| --- | --- | --- |
| **New client** | Always | None |
| **Revised client** | If how it talks to the service changed | None of its own. If a new model or provider changes an AI component's output, that component's evals |
| **New component** | If it calls a service | If AI produces the output: one run, as the baseline |
| **Revised component** | If fetching or service calls changed | If the prompt, model or AI output changed: once before the change, once after |
| **New workflow** | One real source | If it uses AI: one run. Also do one real run with `make run-workflow` |
| **Revised workflow** | Only the sources that changed | If AI steps changed: once before the change, once after |
| **Improving results** | As above | About 3 baseline runs, then one after each change |
| **Docs, or a refactor that changes no behavior** | None | None |

- **Free checks first.** Unit tests, conformance tests and lint must pass before anything paid.
- **Only what changed,** plus one direct caller if its inputs or outputs changed.
- **Start small.** If the cost isn't known, run one case or test first, and work out the rest from it.
- **After a failure, find the cause before rerunning.** At most 3 paid runs of the same check per
  task, not counting the runs for improving results. Never rerun just hoping for a pass.
- **Budget: $1 a day in total,** shared by every task and run that day. It's a ceiling, not a target:
  ideally the actual spend comes in much lower, because several processes run each day. See
  [how to check what's left](../../docs/cost-controls.md#daily-budget-for-checks).
- **Report** the result, the cost and the number of runs in the pull request, including failures. For
  anything skipped, write "Not run", the reason and the command.

**Ask first** before going over the budget, using a new paid service, sending a real email, or writing
to production data. In a scheduled run there's nobody to ask, so skip that check and say so. If an
issue says not to run a check, don't, unless the owner asks for it in a later comment.

**Test email is allowed:** the `email_sender` live test may send its one email to
`AGENTMAIL_TEST_EMAIL_RECIPIENT` without asking. Never send to any other address.

## Unit tests

Apply to every client, component and workflow.

- No network, API keys or real LLM calls. Mock the external parts at the boundary.
- Use temp folders for storage and the database. Workflows get them through `runtime.context`.
- Each test checks one exact behavior and runs fast.
- Workflows: test each node on its own, then the graph wiring with fake components.

## Integration tests

Apply only to code that talks to outside systems: for example the web scraper, the database, the
LLM client and live data sources like arXiv. Pure logic, such as storage on local disk, needs none.

- Use the real services.
- Check the contract only: it runs, the schema is valid, the expected fields are present. Judging
  output quality is the job of evals.
- Fail, rather than skip, when a required env var is missing (the `require_env` fixture).
- Mark them `integration` so they stay out of the default run.
- Keep them few and cheap: one or two cases per service, on the least data that shows it works, such
  as one page, two papers or one short question. Use the cheapest model. Larger datasets that cost
  money belong in evals.
- **Exception:** a component with no AI is measured here, on its known real cases. It may run them
  all, keeping the set small if the service is paid, and check that each answer is right, as `sec_form_d` does with `tests/cases.json`.

## Evals

Apply only to code whose output is produced by an AI model: for example `text_to_structured_data`,
LLM-backed workflow nodes and workflows whose results depend on an LLM. Deterministic code, such
as storage or the database, gets no evals.

- An eval is a set of cases (an input and, where possible, an expected output) run through the
  code and scored by evaluators. Results are printed, not stored yet.
- Prefer code evaluators (schema valid, field matches, counts, no duplicates). Use an LLM judge
  only for subjective quality, with one narrow pass/fail question per judge, and check its verdicts
  against your own labels before trusting it.
- Judge a run by its scores against the agreed targets, not exact asserts. Nothing enforces the
  targets automatically yet.
- Build cases from failures you actually see in outputs. Add a case whenever a new failure turns
  up.
- Components: evals call the component directly. Workflows: evals run the whole graph and score
  the final output, with per-node evals added only where failures are hard to trace.
- Report scores and cost in the pull request, or "Not run" and why.
