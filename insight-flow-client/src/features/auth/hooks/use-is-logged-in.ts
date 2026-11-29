"use client"

import { useAuthBootstrap } from "@/features/auth/hooks/use-auth-bootstrap"
import { useAuthStore } from "@/features/auth/store"

/** Session flag after bootstrap (or an in-memory access token). */
export function useIsLoggedIn() {
  const accessToken = useAuthStore((state) => state.accessToken)
  const bootstrap = useAuthBootstrap()

  return {
    isLoggedIn: Boolean(accessToken),
    isPending: !accessToken && !bootstrap.isFetched,
  }
}
