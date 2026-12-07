export type User = {
  id: string
  email: string
  name: string | null
  is_admin?: boolean
  product_tour_completed?: boolean
  terms_accepted_version?: string | null
  terms_accepted_at?: string | null
  terms_current_version?: string
  needs_terms_acceptance?: boolean
  created_at: string
}

export type UserPreferencesUpdate = {
  product_tour_completed?: boolean
  terms_action?: "accept" | "reject"
}

export type LoginPayload = {
  email: string
  password: string
}

export type RegisterPayload = {
  name: string
  email: string
  password: string
  accept_terms: boolean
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
