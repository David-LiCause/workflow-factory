---
name: revise-client
description: Revise an existing workflow-factory client, such as adding or changing an operation, setting or provider, without breaking the components and workflows that use it. Use when the user asks to extend, change or fix a client.
---

# Revise client

Read [`client.md`](../../../standards/docs/client.md), then the client's `README.md` and `AGENTS.md`, code and tests, and
`SPEC.md` if there is one. Find what uses it: `grep -rn "clients.<name>" clients components workflows apps`.

Components and clients live only in the public workflow-factory repo. In a repo that includes it as
a submodule, stop and make the change in workflow-factory itself.

When [`build-next-issue`](../build-next-issue/SKILL.md) runs this skill, nobody is there to answer:
follow its "Working unattended" rules wherever this one says to ask, agree or wait.

## 1. Agree the change

Agree what changes, and what must keep working.

- **Follow the official client.** Read its current docs, and copy its names and behavior for whatever
  you add. Add only what's needed now.
- **Don't break callers.** Prefer a new method, or an optional parameter with a default. Workflows in
  private repos use these clients too, and the search above can't see them. If a break can't be
  avoided, get the user's go-ahead first.
- **New provider:** keep the same methods and return types, so callers only change a setting. Where
  the provider can't do something, raise a clear error rather than ignoring it.
- **If it's logic, not connection,** it belongs in a component: suggest `create-component` or
  `revise-component`.
- **Agree how the change will be measured:** use the issue's Measurement section, or start from
  [`measurement.md`](../create-prd-and-tdd/references/measurement.md).

## 2. Build

1. Update the unit tests first, and check the new ones fail. Then change the code until they pass.
2. Update every caller that needs it, and any stand-in in the client's `tests/` folder.
3. Add an integration test for a new operation or provider. The tests must implement every agreed
   measure.
4. Update the client's `README.md` and `AGENTS.md`, `SPEC.md` if there is one, `.env.example` for new env vars, and its
   row in the root `AGENTS.md` if that's now wrong. Never edit the root `README.md`: it's written by
   a human.

Add packages with `uv add --package workflow-factory --optional <extra> <package>`. Add a new extra to
`workflow-factory[...]` in the root `pyproject.toml` dev group too, or the tests won't have it.

## 3. Check

```bash
uv run python standards/conformance-tests/client_interface.py   # writes the generated docs
uv run pytest && make conformance-test
uv run ruff check . && uv run ruff format .
```

Fix the client, not `standards/`, and never loosen a test to get a pass.

**Then, if how it talks to the service changed, run its integration tests,** without asking:
`make integration-test name=clients/<name>`. If a new model or provider changes an AI component's
output, run that component's evals too. Follow
[When to run them](../../../standards/docs/testing.md#when-to-run-integration-tests-and-evals).
The budget is $1 a day across all runs, and ideally the actual spend comes in much lower.

## 4. Report

In a few lines: what changed and why, callers affected, test results, each measure against its
target (or "not run" and why), what the checks cost, and anything not run or left open.
