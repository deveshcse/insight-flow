# InsightFlow Server

FastAPI + LangGraph backend (uv, Python 3.13, Neon Postgres / Object Storage). Auth is custom JWT (access + refresh); Neon Auth is not used.

## Setup

```bash
cp .env.example .env   # fill secrets
uv sync
uv run alembic upgrade head
uv run dev
```

Defaults from `.env`: usually `127.0.0.1:8000`. Routes live under `/api`.

| URL | Path |
|-----|------|
| Docs | http://localhost:8000/api/docs |
| Health | http://localhost:8000/api/health |

## Docker

```bash
docker compose up --build
docker compose run --rm api alembic upgrade head
# or: RUN_MIGRATIONS=true docker compose up --build
```

Vercel Container Runtime: build with `Dockerfile.vercel` (listens on `$PORT`). Prefer one-off migrations, not `RUN_MIGRATIONS=true` on every cold start.

See the [root README](../README.md) for required env vars and monorepo overview.
