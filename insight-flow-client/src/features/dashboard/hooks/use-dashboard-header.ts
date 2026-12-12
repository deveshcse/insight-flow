"use client"

import { useEffect } from "react"

import {
  useDashboardHeaderStore,
  type DashboardHeaderCrumb,
} from "@/features/dashboard/store/header-store"

type DashboardHeaderOptions = {
  title: string
  crumbs?: DashboardHeaderCrumb[]
  busy?: boolean
  fetching?: boolean
}

/** Sync page title (and optional parent crumbs) into the shared dashboard header. */
export function useDashboardHeader({
  title,
  crumbs = [],
  busy = false,
  fetching = false,
}: DashboardHeaderOptions) {
  const setHeader = useDashboardHeaderStore((s) => s.setHeader)
  const resetHeader = useDashboardHeaderStore((s) => s.resetHeader)
  const crumbsKey = crumbs
    .map((crumb) => `${crumb.href}\0${crumb.label}`)
    .join("\0")

  useEffect(() => {
    setHeader({ title, crumbs, busy, fetching })
  }, [title, crumbs, crumbsKey, busy, fetching, setHeader])

  useEffect(() => {
    return () => {
      resetHeader()
    }
  }, [resetHeader])
}
