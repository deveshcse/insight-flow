"use client"

import { usePathname, useRouter, useSearchParams } from "next/navigation"

export const DATA_SOURCE_DETAIL_TABS = [
  "connection",
  "schema",
  "schedules",
] as const

export type DataSourceDetailTab = (typeof DATA_SOURCE_DETAIL_TABS)[number]

const DEFAULT_TAB: DataSourceDetailTab = "connection"

export function parseDataSourceDetailTab(
  raw: string | null | undefined
): DataSourceDetailTab {
  if (
    raw &&
    (DATA_SOURCE_DETAIL_TABS as readonly string[]).includes(raw)
  ) {
    return raw as DataSourceDetailTab
  }
  return DEFAULT_TAB
}

/** Keeps Connection / Schema / Schedules in `?tab=` (default omitted). */
export function useDataSourceDetailTab() {
  const router = useRouter()
  const pathname = usePathname()
  const searchParams = useSearchParams()
  const tab = parseDataSourceDetailTab(searchParams.get("tab"))

  const setTab = (nextRaw: string) => {
    const next = parseDataSourceDetailTab(nextRaw)
    const params = new URLSearchParams(searchParams.toString())
    if (next === DEFAULT_TAB) params.delete("tab")
    else params.set("tab", next)
    const query = params.toString()
    router.replace(query ? `${pathname}?${query}` : pathname, {
      scroll: false,
    })
  }

  return { tab, setTab }
}
