# Run Guide For `v1`

This is the first full version of the project.

## Project Location

```text
AI-agentdemo/
└── v1/
```

## Run Backend

```bash
cd v1/backend
python -m venv .venv
```

Windows:

```bash
.venv\Scripts\activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Start backend:

```bash
uvicorn app.main:app --reload
```

Backend URL:

```text
http://localhost:8000
```

## Run Frontend

Open another terminal:

```bash
cd v1/frontend
npm install
npm run dev
```

Frontend URL:

```text
http://localhost:5173
```

## Run With Docker

```bash
cd v1
docker compose up --build
```

## Run Tests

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

Frontend production build:

```bash
cd v1/frontend
npm run build
```

## Health Check

```text
http://localhost:8000/api/health
```
