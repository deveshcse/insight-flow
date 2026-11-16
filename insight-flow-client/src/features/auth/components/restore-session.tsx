"use client"

import { useEffect } from "react"
import { useRouter } from "next/navigation"
import { LoaderCircleIcon } from "lucide-react"

import { useAuthBootstrap } from "@/features/auth/hooks/use-auth-bootstrap"
import { useAuthStore } from "@/features/auth/store"

/**
 * Restores the in-memory access token after the server cookie gate.
 * If the refresh cookie is present but invalid, send the user to login.
 */
export function RestoreSession({ children }: { children: React.ReactNode }) {
  const router = useRouter()
  const accessToken = useAuthStore((state) => state.accessToken)
  const bootstrap = useAuthBootstrap()

  const ready = Boolean(accessToken) || bootstrap.isFetched
  const invalidSession = ready && !accessToken

  useEffect(() => {
    if (invalidSession) {
      router.replace("/login")
    }
  }, [invalidSession, router])

  if (!ready || invalidSession) {
    return (
      <div className="flex min-h-svh items-center justify-center">
        <LoaderCircleIcon className="size-6 animate-spin text-muted-foreground" />
      </div>
    )
  }

  return children
}
