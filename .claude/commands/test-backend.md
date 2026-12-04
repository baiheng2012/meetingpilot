---
description: Run backend tests and summarize failures
allowed-tools: Bash(docker compose run --rm backend pytest:*)
---

Run the backend test suite:

`docker compose run --rm backend pytest -v $ARGUMENTS`

If everything passes, reply with the pass count in one line.
If something fails: show the failing test names, explain the root cause of each in one or two sentences, and propose a minimal fix. Do not apply the fix until I confirm.
