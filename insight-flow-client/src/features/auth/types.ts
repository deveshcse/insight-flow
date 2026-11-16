export type User = {
  id: string
  email: string
  full_name: string | null
}

export type AuthTokens = {
  access_token: string
  refresh_token: string
  token_type: string
}

export type LoginPayload = {
  email: string
  password: string
}

export type RegisterPayload = {
  full_name: string
  email: string
  password: string
}

export type AuthResponse = AuthTokens & {
  user: User
}
