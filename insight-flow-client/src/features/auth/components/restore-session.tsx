"use client"

import { useEffect } from "react"
import { useRouter } from "next/navigation"
import { LoaderCircleIcon } from "lucide-react"

import { useAuthBootstrap } from "@/features/auth/hooks/use-auth-bootstrap"
import { useAuthStore } from "@/features/auth/store"

/**
 * Allow /app when an access token exists.
 * Otherwise restore via /auth/refresh; if that fails, go to login.
 */
export function RestoreSession({ children }: { children: React.ReactNode }) {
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

  if (accessToken) {
    return children
  }

  return (
    <div className="flex h-full min-h-0 flex-1 items-center justify-center">
      <LoaderCircleIcon className="size-6 animate-spin text-muted-foreground" />
    </div>
  )
}
