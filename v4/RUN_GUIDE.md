# Run Guide For `v4`

## Backend

```bash
cd v4/backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

If you want to run the `Structured Support Agent`, set an OpenAI API key first:

```powershell
$env:OPENAI_API_KEY = "sk-..."
```

## Frontend

```bash
cd v4/frontend
npm install
npm run dev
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

## Seeded `v4` Demos

- `Volume 1 Demo` for the original markdown loop
- `Volume 2 Support Demo` for tools, structured output, and guardrails
