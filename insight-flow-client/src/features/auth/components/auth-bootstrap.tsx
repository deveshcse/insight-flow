"use client"

import { useAuthBootstrap } from "@/features/auth/hooks/use-auth-bootstrap"

export function AuthBootstrap() {
  useAuthBootstrap()
  return null
}
