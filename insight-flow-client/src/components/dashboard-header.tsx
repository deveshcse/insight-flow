"use client"

import { usePathname } from "next/navigation"
import { LoaderCircleIcon } from "lucide-react"

import { Separator } from "@/components/ui/separator"
import { SidebarTrigger } from "@/components/ui/sidebar"
import { useDashboardHeaderStore } from "@/features/dashboard/store/header-store"

export const DASHBOARD_HEADER_ACTIONS_ID = "dashboard-header-actions"

function titleFromPath(pathname: string): string {
  if (pathname.startsWith("/app/settings")) return "LLM API keys"
  if (pathname.startsWith("/app/reports")) return "Report"
  if (pathname.startsWith("/app/c/")) return "Conversation"
  if (pathname.startsWith("/app")) return "New chat"
  return "InsightFlow"
}

export function DashboardHeader() {
  const pathname = usePathname()
  const title = useDashboardHeaderStore((s) => s.title)
  const busy = useDashboardHeaderStore((s) => s.busy)
  const fetching = useDashboardHeaderStore((s) => s.fetching)

  const displayTitle = title.trim() || titleFromPath(pathname)

  return (
    <header className="flex h-14 shrink-0 items-center gap-2 border-b px-4">
      <SidebarTrigger className="-ms-1" />
      <Separator orientation="vertical" className="me-2" />
      <div className="flex min-w-0 flex-1 items-center gap-2">
        {busy ? (
          <LoaderCircleIcon className="text-muted-foreground size-3.5 shrink-0 animate-spin" />
        ) : null}
        <h1 className="min-w-0 truncate text-sm font-medium">{displayTitle}</h1>
        {!busy && fetching ? (
          <LoaderCircleIcon className="text-muted-foreground size-3.5 shrink-0 animate-spin" />
        ) : null}
      </div>
      <div
        id={DASHBOARD_HEADER_ACTIONS_ID}
        className="flex shrink-0 items-center empty:hidden"
      />
    </header>
  )
}
