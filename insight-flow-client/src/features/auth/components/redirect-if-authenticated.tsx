"use client"

import { useEffect } from "react"
import { useRouter } from "next/navigation"
import { LoaderCircleIcon } from "lucide-react"

import { useAuthBootstrap } from "@/features/auth/hooks/use-auth-bootstrap"
import { useAuthStore } from "@/features/auth/store"

/**
 * Keep login/register closed while a session exists (or is still restoring).
 * Renders children only after bootstrap confirms the visitor is logged out.
 */
export function RedirectIfAuthenticated({
  redirectTo,
  children,
}: {
  redirectTo: string
  children: React.ReactNode
}) {
  const router = useRouter()
  const accessToken = useAuthStore((state) => state.accessToken)
  const bootstrap = useAuthBootstrap()

  const isLoggedIn = Boolean(accessToken)
  const isChecking = !accessToken && !bootstrap.isFetched

  useEffect(() => {
    if (isLoggedIn) {
      router.replace(redirectTo)
    }
  }, [isLoggedIn, redirectTo, router])

  if (isChecking || isLoggedIn) {
    return (
      <div className="flex min-h-48 w-full items-center justify-center">
        <LoaderCircleIcon className="size-6 animate-spin text-muted-foreground" />
      </div>
    )
  }

  return children
}
