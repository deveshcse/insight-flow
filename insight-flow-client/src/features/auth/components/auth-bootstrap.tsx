"use client"

import { useAuthBootstrap } from "@/features/auth/hooks/use-auth-bootstrap"

/** Restores the in-memory access token on public routes. Protected layouts use RequireAuth. */
export function AuthBootstrap() {
  useAuthBootstrap()
  return null
}
