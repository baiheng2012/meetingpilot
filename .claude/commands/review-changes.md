---
description: Review the uncommitted changes like a strict reviewer
allowed-tools: Bash(git status), Bash(git diff:*)
---

Review my uncommitted changes (`git diff` and `git status`).

Check for: bugs, missing tests, N+1 queries in GraphQL resolvers, non-idempotent pipeline code, mutations that do not handle both error channels in the frontend, leaked secrets, and violations of CLAUDE.md conventions.

Output a list ordered by severity (blocker / should-fix / nit). For each item give file:line and a concrete fix. If the change is good, say so briefly instead of inventing issues.
