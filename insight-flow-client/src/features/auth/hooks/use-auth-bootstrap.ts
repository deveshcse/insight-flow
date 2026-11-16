"use client"

import { refreshSession } from "@/features/auth/api/auth"
import { authKeys } from "@/features/auth/api/query-keys"
import { useAuthStore } from "@/features/auth/store"
import { useAppQuery } from "@/hooks/use-app-query"

/** Restore the in-memory access token via the HTTP-only refresh cookie. */
export function useAuthBootstrap() {
  const setAuth = useAuthStore((state) => state.setAuth)
  const clearAuth = useAuthStore((state) => state.clearAuth)
  const accessToken = useAuthStore((state) => state.accessToken)

  return useAppQuery(() => ({
    queryKey: authKeys.bootstrap(),
    queryFn: async () => {
      try {
        const data = await refreshSession()
        setAuth(data.user, data.access_token)
        return data
      } catch {
        clearAuth()
        return null
      }
    },
    enabled: !accessToken,
    retry: false,
    staleTime: Infinity,
    refetchOnWindowFocus: false,
    refetchOnReconnect: false,
  }))
}
