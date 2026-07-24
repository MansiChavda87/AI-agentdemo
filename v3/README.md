# NightMule Agent Board `v2`

`v2` is a Codex-style AI agent board demo inspired by the NightMule Volume 1 loop. It focuses on bounded planning, safe tool use, evaluator-driven retries, live event streaming, global search, and a final human approval gate.

## Project Purpose

This version demonstrates the difference between a simple model response and a controlled agent loop that must:

- plan before acting
- record evidence while acting
- evaluate outputs objectively
- retry only with exact failure feedback
- stop at a human gate before completion

## Volume 1 Concepts

The seeded demo uses a Markdown improvement loop:

- Attempt 1 fails on purpose
- The evaluator records exact failures
- Attempt 2 applies the smallest fix
- The task reaches Human Gate and waits for approval

## Agent Loop

```text
Task -> Plan -> Build -> Test -> Review -> Browser QA -> Human Gate
```

## Architecture

- `backend/`: FastAPI, SQLAlchemy, Pydantic v2, SQLite by default, PostgreSQL-ready connection string support, SSE, Ollama abstraction, deterministic fallback behavior
- `frontend/`: Vue 3, TypeScript, Vite, Pinia, Vue Router, Axios, dark multi-panel workspace UI
- `docker-compose.yml`: local full-stack startup for `v2`

## Screens Overview

- Dashboard
- Tasks list
- New task composer
- Task board
- Search
- Volume 1 demo
- Settings

## Search Behaviour

Search covers:

- task titles
- task requests
- agent activity
- failures
- evidence
- files
- acceptance checks

It updates without a page refresh and keeps the query in the URL.

## Prerequisites

- Python 3.12+ recommended
- Node.js 20+
- npm
- Docker optional
- Ollama optional

## Backend Setup

```bash
cd v2/backend
python -m venv .venv
```

Windows:

```bash
.venv\Scripts\activate
```

Install and run:

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload
```

## Frontend Setup

```bash
cd v2/frontend
npm install
npm run dev
```

## Ollama Setup

Ollama is optional. If it is unavailable, `v2` falls back to deterministic planning and demo responses.

Example:

```bash
ollama pull qwen3:8b
ollama serve
```

## Docker Setup

```bash
cd v2
docker compose up --build
```

For `v3`, SQLite data and generated workspace files are stored in a Docker-managed volume instead of the Windows bind-mounted source tree. This avoids common `database is locked` issues when the board is streaming updates during task execution.

## Environment Variables

### Backend

```env
APP_NAME=NightMule Agent Board
DEBUG=false
DATABASE_URL=sqlite:///./nightmule.db
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=qwen3:8b
OLLAMA_TIMEOUT_SECONDS=60
FRONTEND_URL=http://localhost:5173
MAX_AGENT_ATTEMPTS=4
WORKSPACE_ROOT=./workspaces
```

### Frontend

```env
VITE_API_BASE_URL=http://localhost:8000/api
```

## Database Migration

Alembic scaffolding is included in `backend/alembic/` for future migration work. The current demo auto-creates tables on startup for local use.

## Seed Demo

The backend seeds a `Volume 1 Demo` workspace and the `Markdown Improvement Loop` task automatically on startup.

## Test Commands

Backend:

```bash
cd v2/backend
pytest
```

Frontend:

```bash
cd v2/frontend
npm run test
```

Production build:

```bash
cd v2/frontend
npm run build
```

## API List

- `GET /api/health`
- `GET /api/models`
- `GET /api/workspaces`
- `POST /api/workspaces`
- `GET /api/tasks`
- `POST /api/tasks`
- `GET /api/tasks/{task_id}`
- `PATCH /api/tasks/{task_id}`
- `DELETE /api/tasks/{task_id}`
- `POST /api/tasks/{task_id}/plan`
- `POST /api/tasks/{task_id}/start`
- `POST /api/tasks/{task_id}/pause`
- `POST /api/tasks/{task_id}/resume`
- `POST /api/tasks/{task_id}/stop`
- `POST /api/tasks/{task_id}/retry`
- `GET /api/tasks/{task_id}/events`
- `GET /api/tasks/{task_id}/stream`
- `GET /api/tasks/{task_id}/state`
- `GET /api/tasks/{task_id}/evidence`
- `GET /api/tasks/{task_id}/files`
- `POST /api/tasks/{task_id}/approve`
- `POST /api/tasks/{task_id}/reject`
- `POST /api/tasks/{task_id}/request-changes`
- `GET /api/search`
- `GET /api/demo/volume-1`
- `POST /api/demo/volume-1/reset`

## Troubleshooting

- If Docker pauses on frontend install, rebuild with `docker compose build --no-cache --progress=plain`.
- If the UI cannot reach the backend, verify `VITE_API_BASE_URL`.
- If Ollama is offline, the app should still work in fallback mode.
- If SQLite cannot create files, verify write access inside `v2/backend`.
- If SSE looks stale, refresh the task board or restart the backend.

## Known Limitations

- `v2` uses deterministic worker/reviewer logic for the seeded demo instead of a fully autonomous coding agent.
- Alembic is scaffolded but not yet wired to concrete migrations.
- PostgreSQL support is configuration-ready, but local verification was completed against SQLite.
- The frontend uses custom CSS for the workspace UI rather than a full Tailwind token system.

## Safety Rules

- No unrestricted shell access is exposed through the app
- No destructive production deployment actions are supported
- File access is restricted to the configured workspace root
- Path traversal is rejected
- Human approval is required before final completion in the seeded demo
