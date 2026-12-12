"use client"

import Link from "next/link"
import { usePathname } from "next/navigation"
import { ChevronRightIcon, LoaderCircleIcon } from "lucide-react"

import { useDashboardHeaderStore } from "@/features/dashboard/store/header-store"

function titleFromPath(pathname: string): string {
  if (pathname.startsWith("/app/settings")) return "LLM API keys"
  if (pathname.startsWith("/app/data-sources/")) return "Data source"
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
  const crumbs = useDashboardHeaderStore((s) => s.crumbs)
  const busy = useDashboardHeaderStore((s) => s.busy)
  const fetching = useDashboardHeaderStore((s) => s.fetching)

  const displayTitle = title.trim() || titleFromPath(pathname)

  return (
    <div className="flex min-w-0 flex-1 items-center gap-2">
      {busy ? (
        <LoaderCircleIcon className="size-3.5 shrink-0 animate-spin text-muted-foreground" />
      ) : null}
      <nav
        aria-label="Breadcrumb"
        className="flex min-w-0 flex-1 items-center gap-1 text-sm"
      >
        {crumbs.map((crumb) => (
          <span key={crumb.href} className="flex min-w-0 items-center gap-1">
            <Link
              href={crumb.href}
              className="shrink-0 text-muted-foreground hover:text-foreground"
            >
              {crumb.label}
            </Link>
            <ChevronRightIcon className="size-3.5 shrink-0 text-muted-foreground" />
          </span>
        ))}
        <h1 className="min-w-0 truncate font-medium">{displayTitle}</h1>
      </nav>
      {!busy && fetching ? (
        <LoaderCircleIcon className="size-3.5 shrink-0 animate-spin text-muted-foreground" />
      ) : null}
    </div>
  )
}
