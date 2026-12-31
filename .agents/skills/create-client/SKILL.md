---
name: create-client
description: Create a new shared client in workflow-factory (a connection to an outside system such as an API, database or file store) as a thin wrapper that follows the system's own official client. Use when the user asks to create, add or scaffold a client.
---

# Create client

Read [`client.md`](../../../standards/docs/client.md) and
[`testing.md`](../../../standards/docs/testing.md) first. They define what a client must be; this
skill is the order to work in.

**Keep it simple: copy the official client's pattern, don't invent one.** For AWS S3, that means
`boto3`'s S3 client: its operations, names and settings, cut down to what's needed now.

Components and clients live only in the public workflow-factory repo. In a repo that includes it as
a submodule, stop and make the change in workflow-factory itself.

When [`build-next-issue`](../build-next-issue/SKILL.md) runs this skill, nobody is there to answer:
follow its "Working unattended" rules wherever this one says to ask, agree or wait.

## 1. Agree the scope

Start from the task issue if there is one, and ask only about what's missing: the outside system,
the operations needed now, and how it signs in.

- **Check that it's needed.** An existing client may already cover it, or nearly: `storage` is meant
  to take `s3://` paths. If so, suggest using it, or `revise-client`. If it holds nothing between
  calls, it's a component: suggest `create-component`.
- **Read the official client's current docs,** not just what you remember. If there's no official
  client, use the most widely used one, or the API's own docs.
- **Agree how it will be measured:** what, how and the target. Use the issue's Measurement section, or
  start from [`measurement.md`](../create-prd-and-tdd/references/measurement.md).

Show the constructor and method signatures, each next to the official call it wraps, and the measures,
and wait for the user's go-ahead. After that, work through to the end, stopping only if the scope turns
out to be wrong.

## 2. Build

1. Copy the template, following its [AGENTS.md](../../../standards/templates/client/AGENTS.md).
2. Write the constructor and methods:
   - **Only the operations needed now,** usually one method for each official call.
   - **Official names** for methods, parameters and settings, in snake_case, and its usual env vars.
   - **Leave to the official client** what it already does, such as retries, paging and sign-in.
   - **Where the standard differs, the standard wins:** return plain data or Pydantic models, never
     the official client's objects, and raise the client's own errors.
3. Write unit tests for each method and error, and check they fail for the right reason. Use
   something local, or a stand-in in the client's `tests/` folder.
4. Write the code until they pass. If a test is wrong, fix it to match the agreed scope and say so;
   never loosen one to get a pass.
5. Write one or two cheap integration tests if the README header calls for them. They must
   implement every agreed measure. Clients have no evals.
6. Fill in the client's `README.md` (its fixed sections only) and `AGENTS.md` (everything else),
   linking the official docs. Add its env vars to `.env.example`, and
   the client to the table in the root `AGENTS.md`. Never edit the root `README.md`: it's written by
   a human.

Add packages with `uv add --package workflow-factory --optional <extra> <package>`. Add a new extra to
`workflow-factory[...]` in the root `pyproject.toml` dev group too, or the tests won't have it.

## 3. Check

```bash
uv run python standards/conformance-tests/client_interface.py   # writes the generated docs
uv run pytest && make conformance-test
uv run ruff check . && uv run ruff format .
```

If a conformance test fails, fix the client, not `standards/`.

**Then run its integration tests,** without asking: `make integration-test name=clients/<name>`. A new
client isn't done until it has worked against the real service. Follow
[When to run them](../../../standards/docs/testing.md#when-to-run-integration-tests-and-evals).
The budget is $1 a day across all runs, and ideally the actual spend comes in much lower.

## 4. Report

In a few lines: what it connects to, its methods, where it differs from the official client and why,
test results, each measure against its target (or "not run" and why), what the checks
cost, and anything not run or left open.
