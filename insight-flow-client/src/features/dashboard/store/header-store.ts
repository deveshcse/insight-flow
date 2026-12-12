"use client"

import { create } from "zustand"

export const DASHBOARD_HEADER_ACTIONS_ID = "dashboard-header-actions"

export type DashboardHeaderCrumb = {
  label: string
  href: string
}

type DashboardHeaderState = {
  title: string
  crumbs: DashboardHeaderCrumb[]
  busy: boolean
  fetching: boolean
  setHeader: (
    patch: Partial<
      Pick<DashboardHeaderState, "title" | "crumbs" | "busy" | "fetching">
    >
  ) => void
  resetHeader: () => void
}

const INITIAL = {
  title: "",
  crumbs: [] as DashboardHeaderCrumb[],
  busy: false,
  fetching: false,
}

export const useDashboardHeaderStore = create<DashboardHeaderState>((set) => ({
  ...INITIAL,
  setHeader: (patch) => set(patch),
  resetHeader: () => set(INITIAL),
}))
