"use client"

import { useEffect } from "react"
import { useRouter } from "next/navigation"

import { useAuthBootstrap } from "@/features/auth/hooks/use-auth-bootstrap"
import { useAuthStore } from "@/features/auth/store"
import { Spinner } from "@/components/ui/spinner"

/**
 * Session + admin gate for /admin routes.
 * Restores the access token, then sends non-admins to /app.
 */
export function RequireAdmin({ children }: { children: React.ReactNode }) {
  const router = useRouter()
  const accessToken = useAuthStore((state) => state.accessToken)
  const user = useAuthStore((state) => state.user)
  const bootstrap = useAuthBootstrap()

  const refreshFailed =
    !accessToken && bootstrap.isFetched && bootstrap.data === null
  const sessionReady = Boolean(accessToken && user)
  const isAdmin = Boolean(user?.is_admin)

  useEffect(() => {
    if (refreshFailed) {
      router.replace("/login")
      return
    }
    if (sessionReady && !isAdmin) {
      router.replace("/app")
    }
  }, [refreshFailed, sessionReady, isAdmin, router])

  if (refreshFailed || (sessionReady && !isAdmin)) {
    return null
  }

  if (!sessionReady) {
    return (
      <div className="flex min-h-svh items-center justify-center">
        <Spinner className="size-6" />
      </div>
    )
  }

  return <>{children}</>
}
