# How to measure each part

Every new or changed client, component and workflow needs an agreed way to tell how well it
performs, chosen before it's built. Start from its row:

| Part | Quality measure | Built as | Also record |
| --- | --- | --- | --- |
| Client | Each operation used works against the real service, or a local one if it has no service; failures raise the client's own errors | Integration tests (unit tests if local only). No evals | Time per call (`--durations=0`); cost if the service is paid |
| Component, AI output | Scores against expected outputs, such as share of rows found and fields right | `evals/`, with code evaluators where possible | `cost_usd` and `duration_s` from `Metrics` |
| Component, no AI | Share of known real cases it gets right | Cases in `tests/cases.json`: unit tests on saved responses, integration tests live. Example: [`sec_form_d`](../../../../components/sec_form_d/tests/cases.json). Pure logic needs only unit tests | `duration_s`; `cost_usd` if a service is paid |
| Workflow, AI output | Scores on the final output of a whole run: expected rows found, no extras or duplicates, fields right | `evals/`, on saved inputs | Cost, duration and `errors` per run |
| Workflow, no AI | Expected rows written from saved inputs, no duplicates | Unit test of the full graph, plus an integration test of one real source | Duration and `errors` per run; cost if a service is paid |

For each part, write one line per measure: **what is measured, how (which cases, how many, where the
expected answers come from), and the target.** For example:

- Funding rounds found: `evals/`, 5 saved listing pages labeled by the user. Target: at least 90%.
- Cost: `cost_usd` over the same cases. Target: under $0.05 a page.

Rules:

- **Few measures.** One or two for quality, plus cost or time where it matters.
- **Real cases, including hard ones.** Known answers come from the user or a source they trust, never
  from the output of the code being measured.
- **A change keeps the existing measures,** and adds a case for the new behavior.
- **No basis for a target yet?** Write "baseline first", and set the target after the first run.
- **Plan to run it.** Whoever builds the change, including a scheduled run, also runs its checks,
  following [When to run them](../../../../standards/docs/testing.md#when-to-run-integration-tests-and-evals).
  Keep cases few enough for the default budget of $1 a day across all runs. Ideally the actual spend
  comes in much lower. A target nobody has checked is never reported as met.

[`testing.md`](../../../../standards/docs/testing.md) has the rules for writing each type.
