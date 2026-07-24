# NightMule v5 — Live AI Agent

**No hardcoded stubs. Real LLM. Live tools. Dark Factory loop.**

## What's New in v5

| Feature | v4 | v5 |
|---|---|---|
| **Agent** | OpenAI SDK (hardcoded tools) | **Live LLM agent** with dynamic tool calling |
| **Web search** | V4 support agent tool | **Universal tool** — any question can use it |
| **Chat** | Task conversation panel | **Dedicated chat board** like ChatGPT |
| **Tasks** | Part of task flow | **Separate Dark Factory** tab with autonomous loops |
| **Hardcoded code** | `generate_candidate` stub, `evaluate_summary` | **Zero hardcoded stubs** — everything through LLM |
| **Provider** | OpenAI SDK required | **OpenRouter + Ollama chain** — works with either |

## Architecture

```
You type a message
      ↓
  Chat Page (frontend)
      ↓
  Chat API (backend)
      ↓
  Live Agent (LLM + tools)
   ├── web_search() → DuckDuckGo
   ├── web_fetch_page() → reads URLs
   └── LLM reasoning → answer
      ↓
  Dark Factory (for tasks)
   ├── Build → LLM generates
   ├── Evaluate → LLM judges
   ├── Refine → LLM retries with feedback
   └── Loop → up to N attempts
```

## Backend

```
v5/backend/
├── app/
│   ├── main.py              # FastAPI app
│   ├── core/config.py        # Settings
│   ├── agents/
│   │   ├── agent.py          # Live agent (LLM + tool calling)
│   │   ├── tools.py          # Dynamic tool registry
│   │   └── loop.py           # Dark Factory loop
│   ├── services/
│   │   ├── llm_service.py    # OpenRouter → Ollama chain
│   │   ├── chat_service.py   # Chat management
│   │   └── web_search_service.py  # DuckDuckGo scraper
│   └── api/
│       └── chat.py           # Chat + Task endpoints
└── requirements.txt
```

## Frontend

```
v5/frontend/
├── src/
│   ├── layouts/AppLayout.vue   # Sidebar + main area
│   ├── pages/
│   │   ├── ChatPage.vue        # ChatGPT-like chat
│   │   └── TasksPage.vue       # Dark Factory tasks
│   ├── stores/chatStore.ts     # Pinia store
│   └── api/client.ts           # API client
└── package.json
```

## Run It

### Backend

```bash
cd v5/backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Set your API key (OpenRouter recommended)
export OPENROUTER_API_KEY="sk-or-v1-..."

# Optional: Ollama for fallback
ollama serve

uvicorn app.main:app --reload
```

### Frontend

```bash
cd v5/frontend
npm install
npm run dev
```

## Docker

```bash
cd v5
docker compose up --build
```

Backend: `http://localhost:8000/api/health`

Frontend: `http://localhost:5173`

## API Endpoints

| Method | Path | Description |
|---|---|---|
| GET | `/api/health` | Health check |
| GET | `/api/chat/conversations` | List conversations |
| POST | `/api/chat/conversations` | New conversation |
| GET | `/api/chat/conversations/:id` | Get conversation + messages |
| POST | `/api/chat/conversations/:id/messages` | Send message (agent responds) |
| POST | `/api/chat/tasks` | Run Dark Factory task |

## Key Design Decisions

1. **No hardcoded code** — every response comes from the LLM, not from stubs
2. **Tools are dynamic** — adding a new tool is one function + one schema entry
3. **Provider chain** — tries OpenRouter first, falls back to Ollama automatically
4. **Dark Factory** — autonomous retry with real LLM failure analysis
5. **Chat is primary** — the core interface is a chat with a live agent
6. **Tasks are separate** — structured goals with evaluation loops
