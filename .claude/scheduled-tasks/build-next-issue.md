---
# A record of the cloud scheduled task that builds [AI] issues in this repo. It doesn't sync: change
# this file first, then ask Claude to update the live task (claude.ai/code/routines) to match.
name: workflow-factory-build-next-issue
repository: David-LiCause/workflow-factory
schedule: "7 7 * * *"
timezone: America/New_York
model: claude-sonnet-5-6
# Full network access, plus the test keys for integration tests and evals; a check whose key is missing
# is skipped. Never add METRICS_*, IRL_EVENTS_DIGEST_RECIPIENT or a production database URL.
environment: Workflow Factory
connectors: none
tools: [Bash, Read, Write, Edit, Glob, Grep, Skill]
---
Run the build-next-issue skill. Nobody is available to answer questions.
