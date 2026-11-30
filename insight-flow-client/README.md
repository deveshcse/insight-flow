# InsightFlow Client

Next.js 16 App Router UI (shadcn/ui, AG-UI chat, Recharts).

## Setup

```bash
cp .env.example .env.local   # npm run dev
# cp .env.example .env       # Docker Compose build args
npm install
npm run dev
```

Set `NEXT_PUBLIC_API_URL` to a running API (this app does not start the server). Defaults: app `http://localhost:3000`, API `http://localhost:8000/api`.

## Docker

```bash
docker compose up --build
```

Requires a reachable InsightFlow API and matching `NEXT_PUBLIC_*` build args.

See the [root README](../README.md) for monorepo overview.
