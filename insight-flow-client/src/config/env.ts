type PublicEnv = {
  NEXT_PUBLIC_APP_URL: string
  NEXT_PUBLIC_API_URL: string
}

function defaultApiBaseUrl(): string {
  // Vercel same-origin rewrite → insight-flow-server (see root vercel.json).
  if (process.env.VERCEL) return "/api"
  // Local uv / Docker: browser hits FastAPI directly (CORS). Prefer localhost
  // (not 127.0.0.1) so refresh cookies stay same-site with :3000.
  return "http://localhost:8000/api"
}

export const env: PublicEnv = {
  NEXT_PUBLIC_APP_URL:
    process.env.NEXT_PUBLIC_APP_URL ?? "http://localhost:3000",
  NEXT_PUBLIC_API_URL:
    process.env.NEXT_PUBLIC_API_URL ?? defaultApiBaseUrl(),
}
