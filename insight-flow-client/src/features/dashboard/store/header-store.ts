"use client"

import { create } from "zustand"

type DashboardHeaderState = {
  title: string
  busy: boolean
  fetching: boolean
  setHeader: (
    patch: Partial<Pick<DashboardHeaderState, "title" | "busy" | "fetching">>
  ) => void
  resetHeader: () => void
}

const INITIAL = {
  title: "",
  busy: false,
  fetching: false,
}

export const useDashboardHeaderStore = create<DashboardHeaderState>((set) => ({
  ...INITIAL,
  setHeader: (patch) => set(patch),
  resetHeader: () => set(INITIAL),
}))
