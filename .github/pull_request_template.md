<!-- The reviewer reads this, not the code. Aim for two minutes, 250 words at most. Keep every
     section, write "None" where one is empty, and delete these comments.
     build-next-issue fills this in too: one template for every pull request. -->

Closes #<issue>
<!-- Stacked pull requests, on the same line: ". **Stack:** 2 of 3, merge after #41." -->

## What changed
<!-- Up to 3 bullets: what someone can do now that they couldn't before, not how the code works.
     If callers, saved data or dependencies are affected, say how. -->

## Review
<!-- One row per client, component or workflow changed; if none, replace the table with "None".
     - README: link to its README in this branch.
     - Evals: each score, before → after, and the number of cases. "n/a" for clients and for code
       with no AI output.
     - Cost: USD per run, and what was run. "$0" if it calls no paid service.
     - Below the table, one line per integration test or eval run: result, number of runs, total cost.
     - Coverage: unit tests only, tests excluded. Run both:
         uv run --with pytest-cov pytest <folder> --cov=<folder> --cov-report=
         uv run --with pytest-cov coverage report --omit='*/tests/*,*/evals/*'
     Report only numbers from a run of this branch. Otherwise write "Not run", and put the reason
     and command under "Not run or left open". Never estimate or copy an old score. -->

| Changed | README | Evals | Cost per run | Test coverage |
| --- | --- | --- | --- | --- |
| `<name>` | [README](<link>) | | | |

## Acceptance criteria
<!-- One line per criterion in the issue: tick it if met, and say in a few words how it was checked. -->

- [ ] 

## Assumptions
<!-- Up to 5, one line each: choices the issue didn't settle that the reviewer might reverse. -->

## Not run or left open
<!-- Up to 5, one line each: the command for anything not run, known gaps, and what the reviewer
     must do before or after merging. -->
