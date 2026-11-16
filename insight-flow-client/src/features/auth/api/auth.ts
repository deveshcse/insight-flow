import { apiClient } from "@/lib/api-client"
import type {
  AuthResponse,
  LoginPayload,
  RegisterPayload,
  User,
} from "@/features/auth/types"

export async function login(payload: LoginPayload) {
  const { data } = await apiClient.post<AuthResponse>("/auth/login", payload)
  return data
}

export async function register(payload: RegisterPayload) {
  const { data } = await apiClient.post<AuthResponse>(
    "/auth/register",
    payload
  )
  return data
}

export async function logout() {
  await apiClient.post("/auth/logout")
}

export async function getSession() {
  const { data } = await apiClient.get<User>("/auth/me")
  return data
}
