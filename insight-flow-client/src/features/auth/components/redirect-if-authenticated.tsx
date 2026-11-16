"use client"

import { useEffect } from "react"
import { useRouter } from "next/navigation"

import { useAuthStore } from "@/features/auth/store"

/** If an access token is already in memory, leave the auth screens. */
export function RedirectIfAuthenticated({
  redirectTo,
}: {
  redirectTo: string
}) {
  const router = useRouter()
  const accessToken = useAuthStore((state) => state.accessToken)

  useEffect(() => {
    if (accessToken) {
      router.replace(redirectTo)
    }
  }, [accessToken, redirectTo, router])

  return null
}
