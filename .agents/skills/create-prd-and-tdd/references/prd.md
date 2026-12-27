# Mode 1: PRD

Agree what to build and why. Leave how to build it for mode 2.

## 1. Interview

Read the root `AGENTS.md` first, so you don't ask what the repo already answers. For a new workflow,
start with whether it should be public or private, unless the user has said. Then ask two or three
questions at a time, until you can fill in every section of the
[feature template](../../../../.github/ISSUE_TEMPLATE/feature.md) except Technical design.

- Push for specifics: a real example of the input, and of the output the user wants.
- Challenge scope: what is the smallest version that would be useful?
- Agree how performance will be measured: what, how it's checked, and the target, such as "finds 90%
  of the funding rounds on 5 hand-labeled pages" or "under $1 a run". Ask who can supply the known
  right answers. [`measurement.md`](measurement.md) has the usual measures, with or without AI.
- If the user doesn't know, suggest an answer or record an open question. Don't guess silently.

## 2. Draft

Show the PRD in the conversation, one page at most. Revise it until the user is happy.

## 3. Checkpoint: approve the PRD

Ask the user to approve it, naming the repo the issue will go in and whether it's public. Resolve
any open question that would change the scope first. Don't ask for approval until Success measures
has at least one quality measure with a target, or "baseline first".

Once approved, write the body to a temporary file, using the template without its `---` header and
with `**Status:** Approved`. Then create the issue:

```bash
gh api repos/<owner>/<repo>/issues -f title="[Human] <feature>" -F body=@<file> --jq .html_url
```

Share the link, and ask whether to go on to the technical design.
