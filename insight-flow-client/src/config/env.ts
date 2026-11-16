type PublicEnv = {
  NEXT_PUBLIC_APP_URL: string
  NEXT_PUBLIC_API_URL: string
}

export const env: PublicEnv = {
  NEXT_PUBLIC_APP_URL:
    process.env.NEXT_PUBLIC_APP_URL ?? "http://localhost:3000",
  // FastAPI origin (CORS). Prefer localhost (not 127.0.0.1) so refresh
  // cookies stay same-site with NEXT_PUBLIC_APP_URL on localhost:3000.
  NEXT_PUBLIC_API_URL:
    process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000",
}
