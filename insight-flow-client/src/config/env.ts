type PublicEnv = {
  NEXT_PUBLIC_APP_URL: string
  NEXT_PUBLIC_API_URL: string
}

function requirePublicEnv(name: keyof PublicEnv): string {
  const value = process.env[name]?.trim()
  if (!value) {
    throw new Error(`Missing required env: ${name}`)
  }
  return value
}

export const env: PublicEnv = {
  NEXT_PUBLIC_APP_URL: requirePublicEnv("NEXT_PUBLIC_APP_URL"),
  NEXT_PUBLIC_API_URL: requirePublicEnv("NEXT_PUBLIC_API_URL"),
}
