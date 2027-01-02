#!/bin/sh
# Claude Code runs this when a session starts. In a cloud session, it turns on the pre-commit hook
# and installs gitleaks, which the hook needs. Anywhere else, it does nothing.
[ "${CLAUDE_CODE_REMOTE:-}" = "true" ] || exit 0
cd "$(dirname "$0")/../.." || exit 0

problem=""
.github/hooks/install-gitleaks.sh >&2 ||
  problem="gitleaks couldn't be installed, so every commit in this session will be stopped. Don't skip the check with --no-verify. Tell the owner."
git config core.hooksPath .github/hooks ||
  problem="The secret scan couldn't be turned on, so commits in this session aren't checked. Tell the owner."

# The first message is for the person, the second for Claude. Neither stops the session.
if [ -n "$problem" ]; then
  printf '{"systemMessage": "%s", "hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": "%s"}}\n' \
    "$problem" "$problem"
fi
exit 0
