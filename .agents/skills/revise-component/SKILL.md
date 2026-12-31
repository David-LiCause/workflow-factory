---
name: revise-component
description: Revise an existing workflow-factory component, either to change its scope (add or change a capability) or to improve its eval results (accuracy, cost, speed). Use when the user asks to extend, change, optimize or improve a component.
---

# Revise component

Read [`component.md`](../../../standards/docs/component.md), then the component's README, code and
tests. Find what uses it: `grep -rn "components.<name>" workflows components apps`.

Components and clients live only in the public workflow-factory repo. In a repo that includes it as
a submodule, stop and make the change in workflow-factory itself.

When [`build-next-issue`](../build-next-issue/SKILL.md) runs this skill, nobody is there to answer:
follow its "Working unattended" rules wherever this one says to ask, agree or wait.

Pick one path. If the request needs both, finish the scope change first.

| Path | Use when | Interface |
| --- | --- | --- |
| **A. Change the scope** | It should do something new or different | May change |
| **B. Improve the results** | It should do the same thing better, cheaper or faster | Stays the same |

## A. Change the scope

1. Agree what changes, and what must keep working. Prefer additions that don't break callers, such
   as an optional field with a default. If it would become two operations, suggest a new component.
   Agree how the change will be measured: use the issue's Measurement section, or start from
   [`measurement.md`](../create-prd-and-tdd/references/measurement.md).
   If the change affects a prompt, a model or AI output, run the evals once now, before changing
   any code, to compare with later (see [Check](#check)).
2. Update the tests first, and check the new ones fail. Then change the code until they pass.
3. Update every caller, the component's `README.md` and `AGENTS.md`, and `SPEC.md` if there is one. Build the agreed
   measures: add eval cases for new AI behavior, or known cases to the tests if there's no AI. Never
   edit the root `README.md`: it's written by a human.

## B. Improve the results

1. **Agree the target:** the metric to improve, by how much, and what mustn't get worse.
2. **Check the evals can show it.** If there are too few cases, or none cover the problem, add cases
   first and agree them with the user. With no evals, agree another measure, such as success rate
   over a fixed list of pages.
3. **Get a baseline.** Use the budget in the issue, or else the default of $1 a day across all runs.
   Ideally the actual spend comes in much lower:
   `uv run --with pydantic-evals python -m components.<name>.evals.eval_<name>`.
   Scores vary between runs, so run it about three times, and save the output outside the repo.
4. **Change one thing at a time**, rerun the same cases, and keep only what helps.
5. Stop at the target, the budget, or when changes stop helping.

Once the baseline is taken, don't touch the cases or scoring. A gain smaller than the variation
between runs isn't a gain. Don't write code or prompts that only fit the eval cases.

## Check

```bash
uv run python standards/conformance-tests/component_interface.py   # writes the README Inputs and Outputs
uv run pytest && make conformance-test
uv run ruff check . && uv run ruff format .
```

Fix the component, not `standards/`, and never loosen a test to get a pass.

**Then run the checks the change needs,** without asking:

- **Fetching or service calls changed:** `make integration-test name=components/<name>`.
- **The prompt, model or AI output changed:** `make evals name=components/<name>`, and compare with the
  run from before the change. Path B has already done this.
- **Inputs or outputs changed:** also check one direct caller.

Follow [When to run them](../../../standards/docs/testing.md#when-to-run-integration-tests-and-evals).
The budget is $1 a day across all runs, and ideally the actual spend comes in much lower.

## Report

In a few lines: what changed and why, callers affected, test results, each measure against its
target, what the checks cost, and anything not run and why. For path B, add a before and after table with every metric, including
any that got worse.
