# InsightFlow Client

Next.js 16 App Router UI for InsightFlow AI (shadcn/ui + AG-UI chat).

## Setup

```bash
cp .env.example .env.local   # npm run dev
# Also copy to `.env` if you use Docker Compose (build args)
cp .env.example .env
npm install
```

Set `NEXT_PUBLIC_API_URL` to a running InsightFlow API (this app does not start the server).

## Run (Node)

```bash
npm run dev
```

## Docker (this folder only)

```bash
docker compose up --build
```

Or build this folder directly:

```bash
docker build -t insight-flow-web \
  --build-arg NEXT_PUBLIC_APP_URL=http://localhost:3000 \
  --build-arg NEXT_PUBLIC_API_URL=http://localhost:8000/api \
  .
docker run --rm -p 3000:3000 insight-flow-web
```

Production image uses `output: "standalone"` (`node server.js`).

## Adding components

```bash
npx shadcn@latest add button
```

```tsx
import { Button } from "@/components/ui/button";
```
