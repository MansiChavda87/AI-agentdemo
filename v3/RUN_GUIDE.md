# Run Guide For `v2`

`v2` is the NightMule Agent Board version.

## Backend

```bash
cd v2/backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Backend URL:

```text
http://localhost:8000
```

## Frontend

Open another terminal:

```bash
cd v2/frontend
npm install
npm run dev
```

Frontend URL:

```text
http://localhost:5173
```

## Docker

```bash
cd v2
docker compose up --build
```

Note:

- `v3` stores SQLite and workspace runtime data in a Docker volume named `backend_data`
- if you want a fully fresh Docker state, run `docker compose down -v` before starting again

## Tests

Backend:

```bash
cd v2/backend
pytest
```

Frontend:

```bash
cd v2/frontend
npm run test
npm run build
```
