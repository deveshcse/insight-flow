"use client"

import { useEffect } from "react"
import { useRouter } from "next/navigation"

import { useAuthBootstrap } from "@/features/auth/hooks/use-auth-bootstrap"
import { useAuthStore } from "@/features/auth/store"

/**
 * Renderless session guard for /app routes.
 * Restores the in-memory access token via /auth/refresh and redirects to
 * /login if refresh fails, without blocking the dashboard shell from rendering.
 */
export function RestoreSession() {
  const router = useRouter()
  const accessToken = useAuthStore((state) => state.accessToken)
  const bootstrap = useAuthBootstrap()

  const refreshFailed =
    !accessToken && bootstrap.isFetched && bootstrap.data === null

  useEffect(() => {
    if (refreshFailed) {
      router.replace("/login")
    }
  }, [refreshFailed, router])

  return null
}
