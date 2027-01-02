---
name: build-next-project
description: Build a whole project in workflow-factory or workflow-factory-private. Takes the oldest unfinished approved PRD, runs build-next-issue in a subagent for each `[AI]` task in turn, stops when nothing else can be built, and posts the status on the PRD. Run it again to carry on after the owner merges, comments or unblocks something. Use when the user asks to build or continue the next project, or all the tasks of a PRD.
---

# Build next project

Build one PRD's `[AI]` tasks, one at a time, as a stack of pull requests for the owner to review.

**You only coordinate.** Each task is built by a subagent running
[`build-next-issue`](../build-next-issue/SKILL.md). Read that skill first: its repos, `gh api` commands and
[unattended rules](../build-next-issue/SKILL.md#working-unattended) apply here too. Don't write code, fix a
pull request or change an issue yourself, except for the [status comment](#4-update-the-prd).

**Never close the PRD,** even when all its tasks are done. Only the owner does.

## Running it again

One PRD usually takes several runs. Between them, the owner merges pull requests, comments on them, answers
blocked issues and closes `[Human]` tasks. Everything a run needs to know is on GitHub, so each run is the same
and carries on from there:

- **Something was unblocked:** step 1 finishes the blocked pull requests, then step 3 builds what was
  waiting on them.
- **The last run stopped early,** such as for the budget: step 3 picks up the next task.
- **Everything left is still waiting on the owner:** don't retry blocked work, rebuild anything or run paid
  checks. Update the comment and finish.
- **Everything is built:** update the comment, and leave closing the PRD to the owner.

## 1. Get ready

1. **Check that nothing else is running.** The daily `build-next-issue` run uses the same branches. If it
   could start before you finish, ask the user to pause it. Its time is in
   [`.claude/scheduled-tasks/`](../../../.claude/scheduled-tasks/build-next-issue.md).
2. **Check that the working tree is clean.** If it isn't, stop and tell the user. After this step, don't
   ask anything: run unattended.
3. **Bring the open pull requests up to date.** Start one subagent with: "Run the build-next-issue skill.
   Job: Update the open pull requests." This also makes the changes the owner requested, finishes blocked
   work they've commented on, and unblocks issues they've answered.

## 2. Pick the PRD

Use the PRD the user named. Otherwise, take the oldest open issue by `David-LiCause` that:

- has a title starting with `PRD:` and a body that says `**Status:** Approved`, and
- isn't finished: at least one of its sub-issues is open, including those waiting for review or blocked.

```bash
gh api --paginate "repos/{owner}/{repo}/issues?state=open&creator=David-LiCause&sort=created&direction=asc&per_page=100" \
  --jq '.[] | select(.pull_request == null and (.title | startswith("PRD:"))) | {number, title}'
gh api --paginate "repos/{owner}/{repo}/issues/<PRD number>/sub_issues?per_page=100" \
  --jq '.[] | select(.user.login == "David-LiCause") | {number, title, state, labels: [.labels[].name]}'
```

Stay on this PRD for the whole run, even if all its tasks turn out to be waiting. Don't start the next PRD
instead: the user can name it if they want that.

If an older approved PRD is still open but all its sub-issues are closed, only [update its
comment](#4-update-the-prd), unless that already says all tasks are done. If no PRD is unfinished, say so and
finish.

## 3. Build its tasks

Repeat, with one subagent at a time:

1. **Pick the next task:** the first unbuilt one (an open `[AI]` sub-issue with no open factory pull request),
   in the order the PRD lists them, that has no `blocked` label, passes the checks in
   [Pick the issue](../build-next-issue/SKILL.md#2-pick-the-issue) and hasn't been tried in this run. If
   there's none, go to step 4.
2. **Check the budget.** See [what's left today](../../../docs/cost-controls.md#daily-budget-for-checks). If the
   evals or integration tests the task needs might not fit, go to step 4. The next run carries on from there.
3. **Start a new subagent** with: "Run the build-next-issue skill. Job: Build issue #<number>. Nobody is
   available to answer questions." Add nothing else: the issue must stand on its own. Wait for it to finish.
4. **Check the result on GitHub,** not in the subagent's report: the pull request, its status, whether it says
   `Closes` or `Part of`, and its CI checks. If CI fails but the status isn't 🔴, treat it as 🔴. The checks
   [waiting for the owner](../build-next-issue/SKILL.md#wait-for-ci) don't count.
   - **🟢 or 🟡:** carry on, and build on top of it. Don't wait for the owner's decision.
   - **🔴, `Part of` or a blocked issue:** carry on. The tasks that depend on it aren't ready, so step 1
     skips them.
   - **No pull request and no `blocked` label:** the subagent failed. Try once more, then treat the task as
     blocked.
5. **Leave the working tree clean.** If the subagent left changes behind, save them with `git stash -u` and
   mention it in the report.

Let the dependency links decide what a blocker stops, never your own view of how serious it is. A `[Human]`
task counts as built only when the owner closes it.

**Stop early** if a factory pull request or commit appears that this run didn't make (another run is
active; the owner merging one is fine), or if two tasks in a row fail for the same reason, such as GitHub
being unreachable.

## 4. Update the PRD

Always do this, even if nothing was built. Keep **one** status comment on the PRD: find the owner's comment
that starts with `🤖 **Project status**` and replace its text, or post it if there isn't one.

```bash
gh api --paginate "repos/{owner}/{repo}/issues/<PRD number>/comments" --jq '.[]
  | select(.user.login == "David-LiCause" and (.body | startswith("🤖 **Project status**"))) | .id'
gh api -X PATCH repos/{owner}/{repo}/issues/comments/<id> -F body=@<file>    # replace it
gh api repos/{owner}/{repo}/issues/<PRD number>/comments -F body=@<file>     # or post it
```

The owner should understand it in 30 seconds, without opening anything. Use exactly this format:

```markdown
🤖 **Project status** (<date>): <merged> of <total> tasks merged, <open> in review

**Done so far:** <One or two sentences: what works now that didn't before. Not how the code works.>

| Task | Status |
| --- | --- |
| [<short plain name>](<pull request, or issue if there is none>) | <status> |

**Your next step:** <One to three short items, in order, with links.>
```

- **List every task once,** in the PRD's order, including `[Human]` ones and those already merged.
- **Copy the status, don't judge it.** Use one of: ✅ Done, 🟢 Ready to merge, 🟡 Needs your decision, 🔴 Not
  ready, 🔴 Blocked, ⏳ Waiting on <task name>, ⏳ Not started, or 👤 Yours to do. After 🔴 or 🟡, add the reason in
  a few words.
- **If nothing changed since the last run,** update the date and add "No change since <last date>." to the first
  line.
- **When every task is done,** make the next step "Check the success measures, then close this issue."
- **Claim only what's true.** Work that isn't merged is "ready to review", not done.
- **Nothing else:** no test results, costs, assumptions or bare issue numbers. Those are in the pull requests.

## 5. Report

Give the user the same text as the comment and a link to it, then why the run stopped, what the paid
checks cost, and anything you stashed.
