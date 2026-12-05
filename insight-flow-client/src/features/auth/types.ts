export type User = {
  id: string
  email: string
  name: string | null
  is_admin?: boolean
  created_at: string
}

export type LoginPayload = {
  email: string
  password: string
}

export type RegisterPayload = {
  name: string
  email: string
  password: string
}

export type ForgotPasswordPayload = {
  email: string
}

export type ResetPasswordPayload = {
  token: string
  password: string
}

export type MessageResponse = {
  message: string
}

/** Access token in JSON body; refresh token is an HTTP-only cookie. */
export type AuthResponse = {
  access_token: string
  token_type: string
  user: User
}
