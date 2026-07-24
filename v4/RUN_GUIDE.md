# Run Guide For `v4`

## Requirements

| Component | Required? | Notes |
|---|---|---|
| OpenRouter API key | **Yes** (for Support Agent) | Get free at https://openrouter.ai/keys |
| Ollama | Optional | For plan generation + follow-up fallback |
| Python 3.11+ | Yes | |
| Node 18+ | Yes | |

## Quick Start

### 1. Set your OpenRouter API key

```bash
export OPENROUTER_API_KEY="sk-or-v1-..."
```

The Structured Support Agent needs this. Without it, support agent tasks will block.

### 2. Start Ollama (optional, recommended)

```bash
ollama pull qwen3:8b
ollama serve
```

Ollama handles plan generation and follow-up fallbacks. If it's not running, plan creation uses deterministic fallback and follow-ups skip to generic response.

### 3. Backend

```bash
cd v4/backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### 4. Frontend

```bash
cd v4/frontend
npm install
npm run dev
```

## URLs

- **Frontend:** http://localhost:5173
- **Backend:** http://localhost:8000
- **API docs:** http://localhost:8000/docs

## Task Types

| Type | Provider | How to create |
|---|---|---|
| **Support Agent** | OpenRouter (gpt-4o-mini) | New Task → Support Agent |
| **Web Research** | DuckDuckGo (free) | New Task → Web Research |
| **Volume 1 Demo** | Deterministic (no LLM) | New Task → Volume 1 Demo |

## Troubleshooting

**Support agent blocks with API key error:**
```bash
# Make sure OPENROUTER_API_KEY is set
echo $OPENROUTER_API_KEY
```

**Plan creation fails:**
Check Ollama is running: `curl http://localhost:11434/api/tags`

**Model not found on OpenRouter:**
Check available models at https://openrouter.ai/models — then update the model field in the New Task form.

## Tests

```bash
cd v4/backend
OPENAI_API_KEY=sk-test PYTHONPATH=. pytest

cd v4/frontend
npm run test
```
