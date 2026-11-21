# InsightFlow Client

Next.js 16 App Router UI for InsightFlow AI (shadcn/ui + AG-UI chat).

## Docker

From the **repo root** (builds with `NEXT_PUBLIC_*` from root `.env`):

```bash
docker compose up --build web
# or full stack:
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

## Adding components

To add components to your app, run the following command:

```bash
npx shadcn@latest add button
```

This will place the ui components in the `components` directory.

## Using components

To use the components in your app, import them as follows:

```tsx
import { Button } from "@/components/ui/button";
```
