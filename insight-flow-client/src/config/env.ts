type PublicEnv = {
  NEXT_PUBLIC_APP_URL: string
  NEXT_PUBLIC_API_URL: string
}

export const env: PublicEnv = {
  NEXT_PUBLIC_APP_URL: process.env.NEXT_PUBLIC_APP_URL?.trim() ?? "",
  NEXT_PUBLIC_API_URL: process.env.NEXT_PUBLIC_API_URL?.trim() ?? "",
}
