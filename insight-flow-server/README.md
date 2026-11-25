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
uv run dev
```

Defaults come from `.env` (`API_HOST`, `API_PORT`, usually `127.0.0.1:8000`). Reload is on in development.

Equivalent long form:

```bash
uv run uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

## Docker

From the **repo root** (loads root `.env`; compose forces `API_HOST=0.0.0.0`):

```bash
docker compose up --build api
docker compose run --rm api alembic upgrade head
```

Or build/run the image directly from this folder:

```bash
docker build -t insight-flow-api .
docker run --rm --env-file ../.env -e API_HOST=0.0.0.0 -p 8000:8000 insight-flow-api
```

**Vercel Container Runtime** uses `Dockerfile.vercel` (same multi-stage image; listens on `$PORT`, default `8000`):

```bash
docker build --no-cache -f Dockerfile.vercel -t insight-flow-api:vercel .
docker run --rm --env-file ../.env -e PORT=8000 -p 8000:8000 insight-flow-api:vercel
```

Set `RUN_MIGRATIONS=true` to run `alembic upgrade head` before uvicorn. Prefer running migrations as a one-off job, not on every cold start.
## Migrations (Alembic)

```bash
uv run alembic revision --autogenerate -m "message"
uv run alembic upgrade head
```

- API root: http://localhost:8000/api
- Health: http://localhost:8000/api/health
- Docs: http://localhost:8000/api/docs
- Auth: `/api/auth/register`, `/login`, `/refresh`, `/logout`, `/forgot-password`, `/reset-password`, `/me`
- Documents: `/documents` (upload/list/get/download/profile/delete; requires Bearer token). CSV uploads are auto-profiled.
