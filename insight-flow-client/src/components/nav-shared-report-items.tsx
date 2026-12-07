"use client"

import { FileBarChartIcon, LoaderCircleIcon } from "lucide-react"

import {
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
} from "@/components/ui/sidebar"
import { useSharePathToken } from "@/features/analysis/hooks/use-share-path-token"
import { useSharedReports } from "@/features/reports/hooks/use-share-report-mutations"

/** Owner reports visible via the active share token (titles only; no private actions). */
export function NavSharedReportItems() {
  const shareToken = useSharePathToken()
  const { data: reports = [], isLoading, isError } = useSharedReports(
    shareToken,
    Boolean(shareToken)
  )

  return (
    <SidebarMenu>
      {!shareToken ? (
        <SidebarMenuItem>
          <span className="px-2 text-xs text-muted-foreground">
            Shared reports unavailable
          </span>
        </SidebarMenuItem>
      ) : isLoading ? (
        <SidebarMenuItem>
          <span className="flex items-center gap-2 px-2 text-xs text-muted-foreground">
            <LoaderCircleIcon className="size-3.5 animate-spin" />
            Loading…
          </span>
        </SidebarMenuItem>
      ) : isError ? (
        <SidebarMenuItem>
          <span className="px-2 text-xs text-destructive">
            Could not load reports
          </span>
        </SidebarMenuItem>
      ) : reports.length === 0 ? (
        <SidebarMenuItem>
          <span className="px-2 text-xs text-muted-foreground">
            No reports yet
          </span>
        </SidebarMenuItem>
      ) : (
        reports.map((report) => (
          <SidebarMenuItem key={report.id}>
            <SidebarMenuButton tooltip={report.title}>
              <FileBarChartIcon />
              <span className="truncate">{report.title}</span>
            </SidebarMenuButton>
          </SidebarMenuItem>
        ))
      )}
    </SidebarMenu>
  )
}
