"use client"

import { usePathname } from "next/navigation"
import { LoaderCircleIcon } from "lucide-react"

import { useDashboardHeaderStore } from "@/features/dashboard/store/header-store"

function titleFromPath(pathname: string): string {
  if (pathname.startsWith("/app/settings")) return "LLM API keys"
  if (pathname.startsWith("/app/data-sources")) return "Data sources"
  if (pathname.startsWith("/app/reports")) return "Report"
  if (pathname.startsWith("/app/c/")) return "Conversation"
  if (pathname === "/app" || pathname === "/app/") return "New chat"
  if (pathname.startsWith("/app")) return "InsightFlow"
  return "InsightFlow"
}

/** Thin client leaf for the reactive dashboard header title and loading dot. */
export function DashboardHeaderTitle() {
  const pathname = usePathname()
  const title = useDashboardHeaderStore((s) => s.title)
  const busy = useDashboardHeaderStore((s) => s.busy)
  const fetching = useDashboardHeaderStore((s) => s.fetching)

  const displayTitle = title.trim() || titleFromPath(pathname)

  return (
    <div className="flex min-w-0 flex-1 items-center gap-2">
      {busy ? (
        <LoaderCircleIcon className="text-muted-foreground size-3.5 shrink-0 animate-spin" />
      ) : null}
      <h1 className="min-w-0 truncate text-sm font-medium">{displayTitle}</h1>
      {!busy && fetching ? (
        <LoaderCircleIcon className="text-muted-foreground size-3.5 shrink-0 animate-spin" />
      ) : null}
    </div>
  )
}
