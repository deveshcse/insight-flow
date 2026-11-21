"use client"

import { useEffect } from "react"

import { useDashboardHeaderStore } from "@/features/dashboard/store/header-store"

type DashboardHeaderOptions = {
  title: string
  busy?: boolean
  fetching?: boolean
}

/** Sync page title into the shared dashboard layout header. */
export function useDashboardHeader({
  title,
  busy = false,
  fetching = false,
}: DashboardHeaderOptions) {
  const setHeader = useDashboardHeaderStore((s) => s.setHeader)
  const resetHeader = useDashboardHeaderStore((s) => s.resetHeader)

  useEffect(() => {
    setHeader({ title, busy, fetching })
  }, [title, busy, fetching, setHeader])

  useEffect(() => {
    return () => {
      resetHeader()
    }
  }, [resetHeader])
}
