---
name: create-workflow
description: Create a new LangGraph workflow in workflow-factory from the workflow template, built from existing components. Use when the user asks to create, seed or scaffold a workflow.
---

# Create workflow

Read [`workflow.md`](../../../standards/docs/workflow.md) and
[`testing.md`](../../../standards/docs/testing.md) first. They define what a workflow must be; this
skill is the order to work in.

In a repo that includes workflow-factory as a submodule, such as `workflow-factory-private`, the files
linked here are under `workflow-factory/`, for example `workflow-factory/standards/docs/workflow.md`.

When [`build-next-issue`](../build-next-issue/SKILL.md) runs this skill, nobody is there to answer:
follow its "Working unattended" rules wherever this one says to ask, agree or wait.

## 1. Agree the scope

Start from the task issue if there is one, and ask only about what's missing:

- **Sources:** where the data comes from, and an example of each.
- **Output:** the tables, their fields, and the key that makes a row unique.
- **Limits:** cost per run, how often it runs, and what it should ignore.
- **Measurement:** what is measured, how and the target. Use the issue's Measurement section, or start
  from [`measurement.md`](../create-prd-and-tdd/references/measurement.md).

Read the READMEs of the existing components and clients, and plan to use them. If one is missing,
stop and tell the user: it's built first, with `create-component` or `create-client`, in the public
workflow-factory repo.

Show the graph as a small diagram with the output tables and measures, and wait for the user's
go-ahead. After that, work through to the end, stopping only if the scope turns out to be wrong.

## 2. Build

1. Set up the project from the template, following its
   [AGENTS.md](../../../standards/templates/workflow/AGENTS.md). To add a workflow to an existing
   project, copy only the `{{workflow}}/` folder and its tests and evals.
2. Define the table models and state first. Choose keys carefully: they decide what counts as a
   duplicate, and are hard to change later.
3. Write unit tests for each node, then one full run with fakes. Check they fail for the right reason.
4. Write the nodes until they pass. Keep them thin, and record expected failures in `errors` so one
   bad source doesn't stop the run.
5. Write integration tests and evals if the `AGENTS.md` header calls for them, using saved real inputs.
   They must implement every agreed measure.
6. Fill in the project's `README.md` and `AGENTS.md`, and add the project to the table in the root `AGENTS.md`.
   Never edit the root `README.md`: it's written by a human.

## 3. Check

```bash
make interface   # writes the generated parts of README.md and AGENTS.md
uv run pytest && make conformance-test
uv run ruff check . && uv run ruff format .
```

If a conformance test fails, fix the workflow, not `standards/`, and never loosen a test to get a
pass.

**Then check it for real,** without asking, in this order:

1. **One real source:** `make integration-test name=workflows/<project>`.
2. **If it uses AI, the evals once:** `make evals name=workflows/<project>`.
3. **One whole run:** `make run-workflow name=workflows/<project>`. It shows problems that fakes can't,
   and uses temporary storage and sends no email. Estimate its cost from the first two.

Follow [When to run them](../../../standards/docs/testing.md#when-to-run-integration-tests-and-evals).
The budget is $1 a day across all runs, and ideally the actual spend comes in much lower.

## 4. Report

In a few lines: what it produces, how to run it, test results, each measure against its target (or
"not run" and why), cost per run, what the checks cost in total, and anything not run or left open.
