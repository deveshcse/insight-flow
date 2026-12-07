"use client"

import { useAuthBootstrap } from "@/features/auth/hooks/use-auth-bootstrap"

/**
 * Renderless soft session restore for public routes (e.g. share).
 * Restores the access token when a refresh cookie exists; never redirects.
 */
export function BootstrapSession() {
  useAuthBootstrap()
  return null
}
