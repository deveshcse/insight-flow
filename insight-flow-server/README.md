# InsightFlow Server

Python FastAPI backend for InsightFlow AI (uv + Supabase PostgreSQL/Storage).

Auth is implemented in this API (access + refresh tokens). Supabase Auth is not used.

## Requirements

- Python **3.13** (managed by uv)
- [uv](https://docs.astral.sh/uv/)
- Repo-root `.env` with `DATABASE_URL`, `JWT_SECRET`, and (later) Resend + Storage keys

## Setup

```bash
uv sync
```

## Run

```bash
uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Auth tables are created automatically in development on startup (or run `uv run python -m app.db.init_db`).

- API root: http://localhost:8000/
- Health: http://localhost:8000/health
- Docs: http://localhost:8000/docs
- Auth: `/auth/register`, `/login`, `/refresh`, `/logout`, `/forgot-password`, `/reset-password`, `/me`
