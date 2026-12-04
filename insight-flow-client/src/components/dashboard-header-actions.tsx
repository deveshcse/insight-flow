"use client"

import { useEffect, useState, type ReactNode } from "react"
import { createPortal } from "react-dom"

import { DASHBOARD_HEADER_ACTIONS_ID } from "@/features/dashboard/store/header-store"

/** Portal page-specific controls into the shared dashboard header. */
export function DashboardHeaderActions({ children }: { children: ReactNode }) {
  const [target, setTarget] = useState<HTMLElement | null>(null)

  useEffect(() => {
    setTarget(document.getElementById(DASHBOARD_HEADER_ACTIONS_ID))
  }, [])

  if (!target) return null
  return createPortal(children, target)
}
