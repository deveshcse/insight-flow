import { refreshAccessToken } from "@/features/auth/lib/refresh-access-token"
import { useAuthStore } from "@/features/auth/store"
import type {
  AuthResponse,
  ForgotPasswordPayload,
  LoginPayload,
  MessageResponse,
  RegisterPayload,
  ResetPasswordPayload,
  User,
  UserPreferencesUpdate,
} from "@/features/auth/types"
import { apiClient } from "@/lib/api-client"

export async function login(payload: LoginPayload) {
  const { data } = await apiClient.post<AuthResponse>("/auth/login", payload)
  return data
}

export async function register(payload: RegisterPayload) {
  const { data } = await apiClient.post<AuthResponse>("/auth/register", payload)
  return data
}

/** Relies on the HTTP-only refresh_token cookie (withCredentials). */
export async function refreshSession(): Promise<AuthResponse> {
  const accessToken = await refreshAccessToken()
  const user = useAuthStore.getState().user
  if (!accessToken || !user) {
    throw new Error("Session refresh failed")
  }
  return {
    access_token: accessToken,
    token_type: "bearer",
    user,
  }
}

export async function logout() {
  await apiClient.post("/auth/logout")
}

export async function getSession() {
  const { data } = await apiClient.get<User>("/auth/me")
  return data
}

export async function updatePreferences(payload: UserPreferencesUpdate) {
  const { data } = await apiClient.patch<User>("/auth/preferences", payload)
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
