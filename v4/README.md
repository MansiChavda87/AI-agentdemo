# NightMule Agent Board `v4`

`v4` extends the existing board with Volume 2 ideas from the handbook: safe tools, structured agent outputs, and explicit guardrails.

## What Is New In `v4`

- A new `Structured Support Agent` task type
- The support flow now runs on the real OpenAI Agents SDK
- Safe tool usage through `read_faq` and `get_order`
- Validated structured support decisions
- Guardrail checks that block invented order data
- Saved `evidence.json` output in the task workspace
- A seeded `Volume 2 Support Demo` workspace alongside the original Volume 1 demo

## Included Task Types

| Task Type | What it does | Needs API Key? |
|---|---|---|
| `Structured Support Agent` | Uses OpenAI Agents SDK with tools + guardrails | **Yes** — OpenRouter or OpenAI |
| `Web Research Agent` | Scrapes DuckDuckGo, ranks findings | No |
| `Volume 1 Demo` | Deterministic markdown improvement loop | No |

## How It Uses AI

| Feature | Provider | Model |
|---|---|---|
| **Support Agent** | OpenRouter (or OpenAI) | `openai/gpt-4o-mini` (default) |
| **Plan generation** | Ollama (local) | `qwen3:8b` |
| **Follow-up messages** | OpenRouter → Ollama fallback | Falls through if one fails |
| **Web research** | None (DuckDuckGo scrape) | No LLM needed |

## Set Up

### 1. Get an OpenRouter key (free)

```bash
# Sign up at https://openrouter.ai/keys
export OPENROUTER_API_KEY="sk-or-v1-..."
```

This is required for the Structured Support Agent. The default model `openai/gpt-4o-mini` costs ~$0.15 per million tokens.

### 2. (Optional) Start Ollama for plan generation

```bash
ollama pull qwen3:8b
ollama serve
```

Ollama is used for plan creation and as a fallback for follow-up messages. Not required for the support agent.

### 3. Run the backend

```bash
cd v4/backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### 4. Run the frontend

```bash
cd v4/frontend
npm install
npm run dev
```

## Seeded Workspaces

- **Volume 1 Demo** — Original markdown improvement loop
- **Volume 2 Support Demo** — FAQ + orders for the support agent

## Guardrails In `v4`

- FAQ must be read before answering
- Order lookup is required when an order ID appears
- Unknown orders must not be invented
- Structured status values must stay inside the approved enum
- Evidence is written to `evidence.json`

## Architecture

```
Request → OpenAI Agents SDK → Safe Tools → Structured Decision → Guardrails → Evidence → Human Gate
                         ↓
                    Ollama (plan generation)
                         ↓
                    DuckDuckGo (web research)
```

## Tests

```bash
cd v4/backend
pytest

cd v4/frontend
npm run test
```
