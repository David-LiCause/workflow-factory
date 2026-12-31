# Mode 2: Technical design

Work through an approved PRD with the user in three stages: agree the architecture, outline the
tasks, then define and create the issues one at a time. Finish each stage before the next, and
don't show work from a later stage early.

## 1. Check the PRD

Read the PRD issue. Stop unless it says `**Status:** Approved` and the user opened it: the repo
is public, so anyone can open an issue. In a private repo, the user's say-so is enough. If the PRD has gaps, go back to mode 1.

## 2. Agree the architecture

Read `standards/docs/`, and the READMEs of the existing components, clients and workflows. Then work
out the high-level design with the user, as a conversation:

- **Core concepts:** the main ideas and data, and what each one means here.
- **System design:** the main parts, what each is responsible for, and how data flows from source to
  output. Add a small diagram if it helps.
- **Hard problems and risks:** what could sink this, the options with their trade-offs, and which one
  you recommend.
- **Measurement:** for each client, component and workflow to be created or changed, what is measured,
  how, and the target. Start from [`measurement.md`](measurement.md), and show one table. Together
  the measures must cover the PRD's success measures.

Ask the user about any choice that is really theirs, such as a paid service. Stay at this level:
no task list, issues or field-by-field detail yet.

**Checkpoint: approve the architecture.** Sum it up in half a page or so, plus the measurement table,
and revise it until the user approves it. A part with no agreed measurement isn't ready to approve.

## 3. Outline the tasks

List what has to be created or revised to build that architecture. Reuse before building new. Each
AI task is one pull request that can be reviewed on its own, and maps to one skill:

| Work | Skill |
| --- | --- |
| New client | `create-client` |
| Change a client | `revise-client` |
| New component | `create-component` |
| Change or improve a component | `revise-component` |
| New workflow | `create-workflow` |
| Change or improve a workflow | `revise-workflow` |
| Any other code or docs, such as a standards change | `none`: the user starts it in a session |
| Something only a human can do, such as granting access or adding a key | No skill: a human task |

Keep the two kinds apart: never put a human's steps inside an AI task. Steps that need the finished
code, such as applying a migration, are a human task that depends on the AI task.

Show one table in build order, so that whatever a task needs comes first: task, AI or human, repo
(public or private), skill, and what it depends on. One line per task; its scope is settled in section 4.
Together the tasks must cover every PRD requirement.

**Checkpoint: approve the outline.** Revise it until the user approves it. Then add the architecture
and the outline to the PRD issue's Technical design section, and change nothing else in it. If
the PRD issue is public, leave out private tasks and details.

`gh api -X PATCH repos/<owner>/<repo>/issues/<PRD number> -F body=@<file>`

## 4. Define and create the issues, one at a time

Take the first task in the outline that has no issue yet, and do all of these steps before you
mention the next one. **Never draft, propose or create more than one issue at a time,** even if the
next ones look obvious.

1. **Propose the issue.** Show a draft from the template for its kind, with its title, its repo and
   what it depends on. Ask about anything unclear.

   **AI task** ([template](../../../../.github/ISSUE_TEMPLATE/ai-task.md), titled `[AI]`): be careful
   about the scope: what's in, what's out, and acceptance criteria that can be checked. Copy its measures from the approved architecture into Measurement, and settle the
   cases: include them or link to them. Building the measurement is part of the task; a target that
   takes a paid run to check goes in Measurement, not the acceptance criteria, because the run may
   have to be skipped. Don't write that a check should be marked "Not run", because that stops the
   builder from running it. Then recommend how it starts, and say why:
   - **By itself:** `build-next-issue` builds it unattended. It has one of the six skills, its scope
     is settled, and its paid checks fit in the budget of $1 a day across all runs (ideally the
     actual spend comes in much lower). An "improve the results" task also needs its own budget and
     target in Measurement. It can be built the day it's created, with nobody to ask, so the issue
     must stand on its own.
   - **By the user, with the `manual-start` label:** everything else, such as a change to `.github/`
     or `standards/`, which the daily run can't edit.

   **Human task** ([template](../../../../.github/ISSUE_TEMPLATE/human-task.md), titled `[Human]`):
   keep it narrow, one task that reads in a minute. First check that AI really can't do it. Look up
   the exact steps in the service's current docs, and never include a key, password, email address
   or database URL.
2. **Checkpoint: approve the issue.** Stop and wait for feedback. Revise the draft until the user
   approves this issue. Approving the outline or an earlier issue doesn't count.
3. **Create it** in its repo, from the template without its `---` header. Keep its `number` and `id`:
   `gh api repos/<owner>/<repo>/issues -f title="<[AI] or [Human]> <task>" -F body=@<file> --jq '.number, .id'`.
   For a manual start, add `-f "labels[]=manual-start"` to that command, so the daily run never sees
   the issue without it.
4. **Link it** to the PRD, then to each task it depends on, unless the link would cross repos (see
   the rules in `SKILL.md`). Both take the `id`, not the number:
   ```bash
   gh api repos/<owner>/<repo>/issues/<PRD number>/sub_issues -F sub_issue_id=<task id>
   gh api repos/<owner>/<repo>/issues/<task number>/dependencies/blocked_by -F issue_id=<other task id>
   ```
5. **Share the link,** then go back to step 1 for the next task.

If defining an issue shows that the outline or the architecture is wrong, stop and agree the change
with the user, update the PRD issue, then carry on. If a step fails, check what already exists
before retrying, so nothing is created twice.

When every task has an issue, check that together they cover every PRD requirement. Finish with links
to the PRD and its tasks, and which task to start with.
