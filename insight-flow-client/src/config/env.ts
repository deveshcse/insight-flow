type PublicEnv = {
  NEXT_PUBLIC_APP_URL: string
  NEXT_PUBLIC_API_URL: string
}

export const env: PublicEnv = {
  NEXT_PUBLIC_APP_URL:
    process.env.NEXT_PUBLIC_APP_URL ?? "http://localhost:3000",
  // Same-origin proxy avoids CORS preflight (OPTIONS) during local chat.
  NEXT_PUBLIC_API_URL:
    process.env.NEXT_PUBLIC_API_URL ?? "/api/proxy",
}
