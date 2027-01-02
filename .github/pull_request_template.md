<!-- The reviewer reads only the four sections above Details, not the code: one minute, about 120
     words plus the tables. Keep every section, in this order, and delete these comments.
     build-next-issue fills this in too: one template for every pull request. -->

## Status: <!-- 🔴 Not ready, 🟡 Needs your decision or 🟢 Ready to merge -->
<!-- Don't judge the status yourself. Use the first of these that matches, and update it whenever
     something changes:
     🔴 Not ready: CI fails, an acceptance criterion isn't met (for part of an issue, one that this
        part covers), or something blocks the work, such as access only the owner can give.
        "Human approval to merge to main" and "Human review of protected files" waiting for the owner
        aren't failures.
     🟡 Needs your decision: a result failed, got worse or missed its target; a check that
        standards/docs/testing.md asks for wasn't run; protected files changed (standards/,
        infrastructure/, .github/, .agents/, .claude/, root README.md); the work differs from the issue; or there's an open
        question, including anything the reviewer must do before or after merging.
     🟢 Ready to merge: none of the above. -->

Closes #<issue>
<!-- If it builds only part of the issue, write "Part of #<issue>" instead, so merging doesn't close it.
     Stacked pull requests, on the same line: ". **Stack:** 2 of 3, merge after #41." -->

## What changed
<!-- One or two sentences: what's different for someone using this, not how the code works. -->

## Results
<!-- One table for each client, component or workflow changed. If none, write "None: <why>" instead.
     Always keep all four rows:
     - "n/a: <why>" if the row doesn't apply, e.g. "n/a: no AI output", or testing.md doesn't ask for it.
     - "Not run: <why>" if it should have been run. Put the command in Details.
     - Start a result with 🔴 if it failed, got worse or missed its target.
     Result: only numbers from a run of this branch. Never estimate or copy an old score.
     Before: the last known number, "New" or "Unknown". Target: from the issue or the README, or "None".
     - Evals: each score, and the number of cases.
     - Cost: USD per run, and what was run. "$0" if it calls no paid service.
     - Integration tests: how many passed, e.g. "17 of 21 pass".
     - Unit test coverage: unit tests only, tests excluded. Run both:
         uv run --with pytest-cov pytest <folder> --cov=<folder> --cov-report=
         uv run --with pytest-cov coverage report --omit='*/tests/*,*/evals/*' -->

**`<name>`** ([README](<link to it in this branch>))

| | Result | Before | Target |
| --- | --- | --- | --- |
| **Evals** | | | |
| **Cost** | | | |
| **Integration tests** | | | |
| **Unit test coverage** | | | |

## Next step
<!-- Match the status:
     🔴 "**Blocked by:**", then what the blocker is and who has to fix it.
     🟡 "**Decide:**", then a numbered list with one item for each reason it's 🟡. Make each a question
        that can be answered in a few words, and end it with "*Suggested: <answer>.*"
     🟢 "Nothing needed. Ready to merge." -->

<details>
<summary><b>Details (optional)</b></summary>

<!-- Nothing here may be news: anything that affects the status is already above. -->

### Acceptance criteria
<!-- One line per criterion in the issue: tick it if met, and say in a few words how it was checked. -->

- [ ] 

### Assumptions
<!-- One line each: choices the issue didn't settle. One that changes saved data, cost, dependencies
     or other code is an open question, so it also goes in Next step. -->

### Checks
<!-- One line per integration test or eval run: command, result, number of runs, total cost, and the
     cause of any failure. Then the command for anything not run. -->

</details>
