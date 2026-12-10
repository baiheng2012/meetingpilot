# MeetingPilot

A mini AI meeting assistant. Paste a meeting transcript and get a summary, decisions and action items,
then ask questions across all your meetings. Inspired by tools like Fellow.

![CI](https://github.com/baiheng2012/meetingpilot/actions/workflows/ci.yml/badge.svg)

![Meeting list and create form](docs/screenshots/01-meetings.png)

## Features
- **Async AI pipeline**: transcript -> structured extraction -> database (Celery + Redis, retries with backoff)
- **Cross-meeting Q&A**: local multilingual embeddings + pgvector (HNSW); answers cite their sources
- **Relay-style GraphQL API**: global IDs, cursor pagination, `ClientIDMutation`
- **React + TypeScript + Relay UI**: colocated fragments, optimistic updates, auto-polling while processing
- **Pluggable AI provider**: `AI_PROVIDER=mock` (free, offline) or `anthropic`
- **Claude Code toolkit** (hooks, slash commands, subagents) and a read-only MCP server

## Screenshots

### Processing state
A new meeting starts as `processing`; the page polls and updates itself when the worker finishes.

![Processing state](docs/screenshots/02-processing.png)

### Summary, decisions and action items
Action items can be ticked with an optimistic update (the UI changes immediately and rolls back on failure).

![Meeting detail](docs/screenshots/03-detail.png)

### Ask across meetings
Semantic search over all transcripts. Each source shows its meeting and vector distance (lower is more relevant).

![Ask page](docs/screenshots/04-ask.png)

When nothing is relevant enough, the system says so instead of guessing.

![Ask page, nothing found](docs/screenshots/05-ask-not-found.png)

## Architecture
```mermaid
flowchart LR
  UI[React + Relay] -->|GraphQL| API[Django + Graphene]
  API --> DB[(Postgres + pgvector)]
  API -->|enqueue after commit| Q[(Redis)]
  Q --> W[Celery worker]
  W -->|extract| AI{AI provider}
  AI --> M[mock rules]
  AI --> C[Claude API]
  W --> DB
  MCP[MCP server] -->|GraphQL, read-only| API
```

## Quick start
```bash
cp .env.example .env
docker compose up -d --build
docker compose run --rm backend python manage.py migrate
cd frontend && npm ci && npm run relay && npx vite
```
Open http://localhost:5173 (GraphiQL: http://localhost:8000/graphql/).
The first processed meeting downloads a ~470MB embedding model into a Docker volume.

The default `AI_PROVIDER=mock` needs no API key. To use Claude, set `ANTHROPIC_API_KEY`
and `AI_PROVIDER=anthropic` in `.env`, then use the Reprocess button on a meeting.

## Tests and evals
```bash
docker compose run --rm backend pytest -v
docker compose run --rm backend python manage.py run_evals --provider mock
```
### Extraction quality
Measured on 3 labeled transcripts, so treat this as a smoke test, not a benchmark.
This is the baseline of the rule-based `mock` provider. A Claude comparison has not been run yet.

| Metric | mock (rules) |
|---|---|
| Decision recall | 1.00 |
| Decision precision | 0.67 |
| Action item recall | 1.00 |
| Action item precision | 0.67 |
| Assignee accuracy | 1.00 |
| Due date accuracy | 1.00 |

The rules find everything they should (recall 1.00) but also flag false positives
(precision 0.67), for example "Today we need to decide on the pricing change." is counted as both a
decision and an action item because it contains the keywords "decide" and "need to".

To compare with Claude: `python manage.py run_evals --provider anthropic` (requires `ANTHROPIC_API_KEY`).

## Engineering notes
- **Idempotent pipeline**: Celery uses `acks_late`, so a task may run twice; each run replaces previous results inside one transaction.
- **Enqueue after commit** (`transaction.on_commit`) so the worker never reads a row that is not committed yet.
- **Retries** only for transient errors (network, 429, 5xx, invalid model output); auth and config errors fail fast.
- **N+1 guarded by a test** that asserts the SQL query count does not grow with data size.
- **Retrieval threshold** calibrated on observed distances (relevant hits around 0.38 to 0.67, unrelated question filtered out at 0.75).
- **Optimistic updates** via Relay `optimisticResponse`; polling uses `fetchQuery` so the page never flashes a loading state.
- **CI** runs backend tests, checks that `schema.graphql` is committed and up to date, and type-checks and builds the frontend.

## Security notes
- Transcripts are untrusted: they are wrapped in tags, the model is told to treat them as data, and output is forced into a fixed schema (tool use) and validated.
- Secrets live in `.env` (git-ignored); the Claude Code settings deny reading it.
- The MCP server is read-only.

## Known limitations
- No authentication; `csrf_exempt` on the GraphQL endpoint is for local development only. Do not expose this publicly with a real API key.
- `toggleActionItem` is not idempotent (toggle semantics); the UI disables the checkbox while a request is in flight. Planned: `setActionItemDone(id, isDone)`.
- A worker killed mid-task can leave a meeting stuck in `PROCESSING`; a timeout sweeper is planned.
- Chunking is by character count; retrieval is vector-only (no keyword hybrid); Q&A has no chat history.
- The UI polls instead of using push (WebSocket/SSE).
- `list_open_action_items` in the MCP server filters in Python over 50 meetings.
- The Claude Code toolkit is built but not yet exercised end to end.
- The eval set is small (3 cases).

## Roadmap
Auth and per-user data, audio upload with transcription, speaker-turn chunking, hybrid search,
idempotent toggle mutation, stuck-task sweeper, MCP SDK 2.x migration, larger eval set.
