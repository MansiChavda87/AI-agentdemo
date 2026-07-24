# AI Agent Demo Versions

This repository is organized version-wise so you have clear evidence of progress and code grouped by release.

## Available Versions

- `v1/` - first complete working version of the AI Call vs Agent Loop demo
- `v2/` - NightMule Agent Board demo with task boards, search, evaluator retries, and human approval
- `v3/` - board-based live research agent with prompt revisions, streaming traces, and saved evidence
- `v4/` - tools, structured-agent, and guardrail version with a seeded multi-tool support workflow

## Run A Version

### Backend

```bash
cd v4/backend
python -m venv .venv
```

Windows:

```bash
.venv\Scripts\activate
```

Install and start:

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### Frontend

Open a second terminal:

```bash
cd v4/frontend
npm install
npm run dev
```

### Docker

```bash
cd v4
docker compose up --build
```

## Future Version Pattern

Keep each release in its own folder:

```text
v1/
v2/
v3/
v4/
```

That way you keep:

- version-wise evidence
- safer change history
- easy comparison between versions

## Important Notes

- `.git/` stays at the repository root so all versions remain in one Git history.
- `.agents/` stays at the root as shared project metadata.
- The current runnable projects are inside the version folders, with `v4/` as the latest implementation.
