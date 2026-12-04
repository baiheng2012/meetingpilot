# MeetingPilot

AI meeting assistant: Django + Graphene (Relay-style GraphQL) backend, React + TypeScript + Relay frontend.

## Layout
- `backend/` Django project (`config/`) and app (`meetings/`). Runs in Docker.
- `frontend/` Vite + React + TS + Relay + Tailwind v4. Runs on the host (WSL) with npm.
- `tools/mcp_server/` MCP server exposing meeting data (read-only).

## Commands
- Backend tests: `docker compose run --rm backend pytest -v`
- Export schema (REQUIRED after any change to GraphQL types/mutations):
  `docker compose run --rm --user $(id -u):$(id -g) backend python manage.py graphql_schema --schema config.schema.schema --out schema.graphql`
- Relay compile (REQUIRED after any change to graphql`` tags): `cd frontend && npm run relay`
- Type check: `cd frontend && npx tsc -b --noEmit`
- Add a Python dependency: `cd backend && uv add <pkg>`, then `docker compose build backend`

## Conventions
- Code identifiers and user-facing output in English; code comments in Chinese.
- Backend: every new GraphQL type uses `interfaces = (relay.Node,)`; mutations use `relay.ClientIDMutation`.
- Backend: AI calls go through `meetings/ai/extraction.py` (provider switch via `AI_PROVIDER`). Tests must never call a real API.
- Backend: pipeline functions must be idempotent (Celery uses `acks_late`).
- Frontend: use Relay fragments colocated with components; fragment names are `<FileName>_<prop>`, operation names start with the file name.
- Frontend: a spread on `node(id:)` needs `@alias`. Handle BOTH `onError` and `errors` in `onCompleted` for mutations.

## Never edit by hand
- `.env`, `uv.lock`, `frontend/package-lock.json`, `frontend/src/__generated__/`, `backend/schema.graphql` (regenerate it instead).

## Definition of done
1. Backend tests pass. 2. `npm run relay` and `tsc` are clean. 3. Schema re-exported if GraphQL changed.
