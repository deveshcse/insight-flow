import { apiClient } from "@/lib/api-client"
import type {
  AuthResponse,
  ForgotPasswordPayload,
  LoginPayload,
  MessageResponse,
  RegisterPayload,
  ResetPasswordPayload,
  User,
} from "@/features/auth/types"

export async function login(payload: LoginPayload) {
  const { data } = await apiClient.post<AuthResponse>("/auth/login", payload)
  return data
}

export async function register(payload: RegisterPayload) {
  const { data } = await apiClient.post<AuthResponse>("/auth/register", payload)
  return data
}

/** Relies on the HTTP-only refresh_token cookie (withCredentials). */
export async function refreshSession() {
  const { data } = await apiClient.post<AuthResponse>("/auth/refresh")
  return data
}

export async function logout() {
  await apiClient.post("/auth/logout")
}

export async function getSession() {
  const { data } = await apiClient.get<User>("/auth/me")
  return data
}

export async function forgotPassword(payload: ForgotPasswordPayload) {
  const { data } = await apiClient.post<MessageResponse>(
    "/auth/forgot-password",
    payload
  )
  return data
}

export async function resetPassword(payload: ResetPasswordPayload) {
  const { data } = await apiClient.post<MessageResponse>(
    "/auth/reset-password",
    payload
  )
  return data
}
