import axios, {
  type AxiosError,
  type InternalAxiosRequestConfig,
} from "axios"

import { env } from "@/config/env"
import { useAuthStore } from "@/features/auth/store"
import type { AuthResponse } from "@/features/auth/types"

type RetryConfig = InternalAxiosRequestConfig & { _retry?: boolean }

export const apiClient = axios.create({
  baseURL: env.NEXT_PUBLIC_API_URL,
  withCredentials: true,
})

apiClient.interceptors.request.use((config) => {
  const token = useAuthStore.getState().accessToken
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  // JSON by default, but never force it for FormData (file uploads).
  if (!(config.data instanceof FormData) && !config.headers["Content-Type"]) {
    config.headers["Content-Type"] = "application/json"
  }
  if (config.data instanceof FormData) {
    delete config.headers["Content-Type"]
  }
  return config
})

let refreshPromise: Promise<string | null> | null = null

async function refreshAccessToken(): Promise<string | null> {
  try {
    // Bare axios call avoids hitting the response interceptor recursively.
    // No JSON body — refresh token comes from the HTTP-only cookie.
    const { data } = await axios.post<AuthResponse>(
      `${env.NEXT_PUBLIC_API_URL}/auth/refresh`,
      undefined,
      { withCredentials: true }
    )
    useAuthStore.getState().setAuth(data.user, data.access_token)
    return data.access_token
  } catch {
    useAuthStore.getState().clearAuth()
    return null
  }
}

function shouldSkipRefresh(url?: string) {
  if (!url) return false
  return (
    url.includes("/auth/login") ||
    url.includes("/auth/register") ||
    url.includes("/auth/refresh") ||
    url.includes("/auth/forgot-password") ||
    url.includes("/auth/reset-password")
  )
}

apiClient.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const original = error.config as RetryConfig | undefined

    if (
      !original ||
      error.response?.status !== 401 ||
      original._retry ||
      shouldSkipRefresh(original.url)
    ) {
      return Promise.reject(error)
    }

    original._retry = true
    refreshPromise ??= refreshAccessToken().finally(() => {
      refreshPromise = null
    })

    const token = await refreshPromise
    if (!token) {
      return Promise.reject(error)
    }

    original.headers.Authorization = `Bearer ${token}`
    return apiClient(original)
  }
)
