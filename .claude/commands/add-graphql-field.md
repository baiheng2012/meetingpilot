---
description: Add a field/mutation end to end (model -> schema -> frontend) following project conventions
argument-hint: <what to add, e.g. "priority field on ActionItem">
---

Implement this change end to end: $ARGUMENTS

Follow this order and stop to report if any step fails:

1. **Plan**: list the files you will touch (model, migration, schema, tests, frontend fragment/mutation). Keep it short.
2. **Backend**: update `backend/meetings/models.py`, create a migration with
   `docker compose run --rm --user $(id -u):$(id -g) backend python manage.py makemigrations meetings`
   and apply it with `docker compose run --rm backend python manage.py migrate`.
3. **GraphQL**: update `backend/meetings/schema.py` (keep Relay conventions in CLAUDE.md).
4. **Tests**: add or update tests in `backend/meetings/`; run `/test-backend`.
5. **Schema export**: regenerate `backend/schema.graphql` with the command in CLAUDE.md.
6. **Frontend**: update the colocated fragment or mutation, then run `npm run relay` and `npx tsc -b --noEmit` in `frontend/`.
7. **Review**: delegate to the `schema-reviewer` subagent and fix anything it flags.

Finish with a short summary: files changed, tests added, and anything I must verify manually in the browser.
