---
name: revise-workflow
description: Revise an existing workflow-factory workflow, either to change its scope (add sources, steps or outputs) or to improve its eval results (accuracy, cost, speed). Use when the user asks to extend, change, optimize or improve a workflow.
---

# Revise workflow

Read [`workflow.md`](../../../standards/docs/workflow.md), then the project's `README.md`,
`AGENTS.md`, graph, nodes and tests.

In a repo that includes workflow-factory as a submodule, such as `workflow-factory-private`, the files
linked here are under `workflow-factory/`, for example `workflow-factory/standards/docs/workflow.md`.

When [`build-next-issue`](../build-next-issue/SKILL.md) runs this skill, nobody is there to answer:
follow its "Working unattended" rules wherever this one says to ask, agree or wait.

Pick one path. If the request needs both, finish the scope change first.

| Path | Use when | Inputs and tables |
| --- | --- | --- |
| **A. Change the scope** | It needs new sources, steps or outputs | May change |
| **B. Improve the results** | It should do the same thing better, cheaper or faster | Stay the same |

If the change belongs inside a component, make it there with `revise-component`, in the public
workflow-factory repo.

## A. Change the scope

1. Agree what changes, and what must keep working. Show the new graph if its shape changes.
   Agree how the change will be measured: use the issue's Measurement section, or start from
   [`measurement.md`](../create-prd-and-tdd/references/measurement.md).
   If the change affects a prompt, a model or AI output, run the evals once now, before changing
   any code, to compare with later (see [Check](#check)).
2. **Protect existing data.** Adding, removing or renaming a table field, or changing its key, makes
   the next run fail with `SchemaMismatchError`, because the database client doesn't migrate tables.
   Agree a plan with the user first. Never drop or rebuild a table that holds data without their
   say-so.
3. Update the tests first, and check the new ones fail. Then change the code until they pass.
4. Update the project's `README.md` and `AGENTS.md`, and build the agreed measures: add eval cases for new AI behavior, or
   known cases to the tests if there's no AI. Never edit the root `README.md`: it's written by a
   human. If the repo has the web app, check whether its dashboards
   (`apps/api/src/workflow_factory_api/workflows/dashboards.py`) use anything you changed.

## B. Improve the results

1. **Agree the target:** the metric to improve, by how much, and what mustn't get worse.
2. **Check the evals can show it.** If there are too few cases, or none cover the problem, add cases
   first and agree them with the user.
3. **Get a baseline.** Use the budget in the issue, or else the default of $1 a day across all runs.
   Ideally the actual spend comes in much lower:
   `uv run --with pydantic-evals python workflows/<project>/evals/eval_<workflow>.py`.
   Scores vary between runs, so run it about three times, and save the output outside the repo.
4. **Find the step to blame** before changing anything: look at what each node produced for the
   failing cases.
5. **Change one thing at a time**, rerun the same cases, and keep only what helps.
6. Stop at the target, the budget, or when changes stop helping.

Once the baseline is taken, don't touch the cases or scoring. A gain smaller than the variation
between runs isn't a gain. Don't write code or prompts that only fit the eval cases.

## Check

```bash
make interface   # writes the generated parts of README.md and AGENTS.md
uv run pytest && make conformance-test
uv run ruff check . && uv run ruff format .
```

Fix the workflow, not `standards/`, and never loosen a test to get a pass.

**Then run the checks the change needs,** without asking:

- **A source was added or changed:** the integration test that covers it, with
  `uv run pytest -m integration <test file>`. If none does, add one for that source.
- **An AI step changed:** `make evals name=workflows/<project>`, and compare with the run from before
  the change. Path B has already done this.

Follow [When to run them](../../../standards/docs/testing.md#when-to-run-integration-tests-and-evals).
The budget is $1 a day across all runs, and ideally the actual spend comes in much lower.

## Report

In a few lines: what changed and why, any effect on existing data, test results, each measure
against its target, what the checks cost, and anything not run and why. For path B, add a before and after table with every
metric, including any that got worse.
