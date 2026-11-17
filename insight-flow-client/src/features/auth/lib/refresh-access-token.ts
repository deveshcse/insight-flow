import axios from "axios"

import { env } from "@/config/env"
import { useAuthStore } from "@/features/auth/store"
import type { AuthResponse } from "@/features/auth/types"

/** Refresh a bit before JWT `exp` so long-lived calls (AG-UI) don't start with a dead token. */
const EXPIRY_SKEW_MS = 60_000

let refreshPromise: Promise<string | null> | null = null

function readJwtExpMs(token: string): number | null {
  try {
    const segment = token.split(".")[1]
    if (!segment) return null
    const json = atob(segment.replace(/-/g, "+").replace(/_/g, "/"))
    const payload = JSON.parse(json) as { exp?: unknown }
    return typeof payload.exp === "number" ? payload.exp * 1000 : null
  } catch {
    return null
  }
}

/** True when missing, unreadable, or within `skewMs` of expiry (default 60s). */
export function isAccessTokenExpiringSoon(
  token: string | null | undefined,
  skewMs = EXPIRY_SKEW_MS
): boolean {
  if (!token) return true
  const expMs = readJwtExpMs(token)
  if (expMs == null) return true
  return Date.now() >= expMs - skewMs
}

/**
 * Single-flight refresh via the HTTP-only cookie.
 * Shared by axios 401 retries, session bootstrap, and AG-UI.
 */
export async function refreshAccessToken(): Promise<string | null> {
  if (refreshPromise) {
    return refreshPromise
  }

  refreshPromise = (async () => {
    try {
      const { data } = await axios.post<AuthResponse>(
        `${env.NEXT_PUBLIC_API_URL}/auth/refresh`,
        undefined,
        { withCredentials: true }
      )
      useAuthStore.getState().setAuth(data.user, data.access_token)
      return data.access_token
    } catch {
      // A parallel refresh (other tab / raced caller) may have already succeeded.
      const current = useAuthStore.getState().accessToken
      if (current && !isAccessTokenExpiringSoon(current, 0)) {
        return current
      }
      useAuthStore.getState().clearAuth()
      return null
    } finally {
      refreshPromise = null
    }
  })()

  return refreshPromise
}

/** Return a non-expired access token, refreshing via cookie when needed. */
export async function ensureAccessToken(): Promise<string | null> {
  const current = useAuthStore.getState().accessToken
  if (current && !isAccessTokenExpiringSoon(current)) {
    return current
  }
  return refreshAccessToken()
}
