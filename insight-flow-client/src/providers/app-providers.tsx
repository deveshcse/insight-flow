"use client"

import type { ReactNode } from "react"

import { Toaster } from "@/components/ui/sonner"
import { AuthBootstrap } from "@/features/auth/components/auth-bootstrap"
import { QueryProvider } from "@/providers/query-provider"
import { ThemeProvider } from "@/providers/theme-provider"

export function AppProviders({ children }: { children: ReactNode }) {
  return (
    <ThemeProvider>
      <QueryProvider>
        <AuthBootstrap />
        {children}
        <Toaster />
      </QueryProvider>
    </ThemeProvider>
  )
}
