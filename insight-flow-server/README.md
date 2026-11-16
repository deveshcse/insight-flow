# InsightFlow Server

Python FastAPI backend for InsightFlow AI (uv + PostgreSQL/Neon).

## Requirements

- Python **3.13** (managed by uv)
- [uv](https://docs.astral.sh/uv/)
- Neon PostgreSQL connection string in the repo-root `.env`

## Setup

From this directory:

```bash
uv sync
```

Ensure repo-root `.env` has `DATABASE_URL` set (see `../.env.example`).

## Run

```bash
uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

- API root: http://localhost:8000/
- Health: http://localhost:8000/health
- Docs: http://localhost:8000/docs
