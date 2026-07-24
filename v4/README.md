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

- `Structured Support Agent`
- `Web Research Agent`
- `Volume 1 Demo`

## Seeded Workspaces

- `Volume 1 Demo`
- `Volume 2 Support Demo`

## Run Backend

```bash
cd v4/backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
set OPENAI_API_KEY=sk-...
uvicorn app.main:app --reload
```

On PowerShell:

```powershell
$env:OPENAI_API_KEY = "sk-..."
```

Backend URL:

```text
http://localhost:8000
```

## Run Frontend

```bash
cd v4/frontend
npm install
npm run dev
```

Frontend URL:

```text
http://localhost:5173
```

## Tests

Backend:

```bash
cd v4/backend
pytest
```

Frontend:

```bash
cd v4/frontend
npm run test
npm run build
```

## Volume 2 Flow

```text
Request -> Safe Tools -> Structured Decision -> Guardrails -> Evidence -> Human Gate
```

## Guardrails In `v4`

- FAQ must be read before answering
- Order lookup is required when an order ID appears
- Unknown orders must not be invented
- Structured status values must stay inside the approved enum
- Evidence is written to `evidence.json`

## OpenAI Agents SDK Notes

- `Structured Support Agent` uses `openai-agents`
- The backend defaults that flow to `gpt-5-nano`
- You must set `OPENAI_API_KEY` before running that task type outside tests
