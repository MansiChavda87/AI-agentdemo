# AI Call and Agent Demo `v1`

This project is a small teaching demo that shows the difference between a single AI model call and an agent loop. Users work through four classification exercises, get an explanation after each answer, review saved attempt history, and watch a safe simulated agent loop over Server-Sent Events.

## Single Call vs Agent Loop

### Single Call

Pattern:

```text
Input -> Model -> Output
```

Good for:

- Summarisation
- Translation
- Classification
- Rewriting
- One-time extraction

### Agent Loop

Pattern:

```text
Goal -> Decide -> Act -> Observe -> Repeat -> Finish
```

Good for:

- Running and repairing tests
- Monitoring tasks
- Using tools
- Searching several sources
- Repeating actions until a condition is satisfied

## Project Purpose

The demo helps learners see that some AI tasks are completed by one prompt and one response, while others require an iterative loop that observes outcomes and keeps acting until the goal is met.

## Architecture Overview

- `backend/`: FastAPI API with Pydantic validation, SQLAlchemy persistence, SQLite storage, Ollama integration, fallback explanations, and SSE for the agent simulation.
- `frontend/`: Vue 3 + TypeScript app built with Vite, using Pinia for exercise state and Vue Router for navigation.
- `docker-compose.yml`: Runs both services together for local demo use.

## Project Structure

```text
AI-agentdemo/
├── v1/
│   ├── backend/
│   │   ├── app/
│   │   │   ├── api/
│   │   │   ├── core/
│   │   │   ├── database/
│   │   │   ├── models/
│   │   │   ├── schemas/
│   │   │   ├── services/
│   │   │   └── main.py
│   │   ├── tests/
│   │   ├── requirements.txt
│   │   ├── .env.example
│   │   └── Dockerfile
│   ├── frontend/
│   │   ├── src/
│   │   ├── tests/
│   │   ├── package.json
│   │   ├── .env.example
│   │   └── Dockerfile
│   ├── docker-compose.yml
│   ├── README.md
│   └── RUN_GUIDE.md
├── .agents/
└── .git/
```

## Prerequisites

- Python 3.11 or newer
- Node.js 20 or newer
- npm
- Ollama optional for AI-generated explanations
- Docker optional

## Backend Setup

```bash
cd v1/backend
python -m venv .venv
```

Windows:

```bash
.venv\Scripts\activate
```

macOS/Linux:

```bash
source .venv/bin/activate
```

Install and run:

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload
```

The backend starts on `http://localhost:8000`.

## Frontend Setup

```bash
cd v1/frontend
npm install
npm run dev
```

The frontend starts on `http://localhost:5173`.

## Ollama Setup

Ollama is optional. If it is not available, the backend uses deterministic fallback explanations so the demo still works.

Example local setup:

```bash
ollama pull qwen3:8b
ollama serve
```

Then keep the backend environment aligned with:

```env
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=qwen3:8b
OLLAMA_TIMEOUT_SECONDS=30
```

You can swap the model for another lightweight Ollama-compatible model such as Llama or Mistral by changing the environment variable instead of editing application code.

## Docker Setup

Run both services together:

```bash
cd v1
docker compose up --build
```

Frontend:

- `http://localhost:5173`

Backend:

- `http://localhost:8000`

## Environment Variables

### Backend

Copy `v1/backend/.env.example` to `.env` and adjust values if needed.

```env
APP_NAME=AI Call and Agent Demo
DEBUG=false
DATABASE_URL=sqlite:///./demo.db
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=qwen3:8b
OLLAMA_TIMEOUT_SECONDS=30
FRONTEND_URL=http://localhost:5173
```

### Frontend

Copy `v1/frontend/.env.example` to `.env`.

```env
VITE_API_BASE_URL=http://localhost:8000/api
```

## API Endpoint List

- `GET /api/health`
- `GET /api/exercises`
- `POST /api/exercises/check`
- `POST /api/exercises/explanation`
- `POST /api/attempts`
- `GET /api/attempts`
- `GET /api/agent-demo/stream`

## Demo Flow

1. Open the home page and read the introduction.
2. Move to the exercise page and classify one scenario at a time.
3. Submit an answer and review the explanation returned by the backend.
4. Continue until all four exercises are complete.
5. Review the result page and saved attempt.
6. Open the Agent Loop Demo page and watch the simulated loop progress from action to observation to decision to retry and finish.

## Test Commands

Backend:

```bash
cd v1/backend
pytest
```

Frontend:

```bash
cd v1/frontend
npm run test
```

Production build:

```bash
cd v1/frontend
npm run build
```

## Troubleshooting

- If the frontend cannot reach the API, confirm `VITE_API_BASE_URL` points to `http://localhost:8000/api`.
- If CORS errors appear, confirm `FRONTEND_URL` matches the frontend origin.
- If Ollama is unavailable, the app should still work with fallback explanations.
- If SQLite file creation fails, confirm the backend process has permission to write inside `v1/backend/`.
- If SSE updates do not appear, confirm the backend is running and `GET /api/agent-demo/stream` is reachable from the browser.

## Notes

- The agent demo is a safe simulation only. It does not run shell commands or modify a real repository.
- The exercises API does not expose correct answers before submission.
- Business logic is kept in services instead of route files.
