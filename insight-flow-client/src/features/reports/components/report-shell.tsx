"use client"

import { useEffect } from "react"
import Link from "next/link"

import { Button } from "@/components/ui/button"
import { useSidebar } from "@/components/ui/sidebar"
import { DashboardHeaderActions } from "@/components/dashboard-header-actions"
import { ReportLoading } from "@/features/reports/components/report-loading"
import { ReportViewPanels } from "@/features/reports/components/report-view-panels"
import { ReportViewToggle } from "@/features/reports/components/report-view-toggle"
import { useReport } from "@/features/reports/hooks/use-reports"
import { withInstantSidebar } from "@/features/reports/lib/sync-sidebar"
import {
  useReportUiStore,
  type ReportViewMode,
} from "@/features/reports/store"
import { useDashboardHeader } from "@/features/dashboard/hooks/use-dashboard-header"

type ReportShellProps = {
  reportId: string
}

export function ReportShell({ reportId }: ReportShellProps) {
  const { setOpen, setOpenMobile } = useSidebar()
  const { data, isLoading, isError, isFetching } = useReport(reportId)
  const viewMode = useReportUiStore((s) => s.viewMode)
  const setViewMode = useReportUiStore((s) => s.setViewMode)
  const resetForReport = useReportUiStore((s) => s.resetForReport)

  useEffect(() => {
    resetForReport()
  }, [reportId, resetForReport])

  const onViewModeChange = (mode: ReportViewMode) => {
    setViewMode(mode)
    withInstantSidebar(() => {
      if (mode === "slide") {
        setOpen(false)
        setOpenMobile(false)
      } else {
        setOpen(true)
      }
    })
  }

  const title = data?.title || "Report"
  const headerTitle = isLoading ? "Loading…" : isError ? "Report" : title
  const hasItems = Boolean(data && data.items.length > 0)

  useDashboardHeader({
    title: headerTitle,
    busy: isLoading,
    fetching: !isLoading && isFetching && Boolean(data),
  })

  return (
    <div className="relative flex h-full min-h-0 flex-1 flex-col">
      {hasItems ? (
        <DashboardHeaderActions>
          <ReportViewToggle mode={viewMode} onModeChange={onViewModeChange} />
        </DashboardHeaderActions>
      ) : null}

      <div className="flex min-h-0 flex-1 flex-col overflow-hidden">
        {isLoading ? (
          <ReportLoading label="Loading report…" />
        ) : isError || !data ? (
          <div className="mx-auto w-full max-w-3xl px-4 py-10">
            <p className="text-sm text-destructive">Report not found.</p>
            <Button asChild variant="outline" size="sm" className="mt-3">
              <Link href="/app">Back to chat</Link>
            </Button>
          </div>
        ) : data.items.length === 0 ? (
          <p className="mx-auto mt-10 w-full max-w-3xl rounded-xl border border-dashed border-border px-4 py-10 text-center text-sm text-muted-foreground">
            No charts yet. Use{" "}
            <span className="font-medium">Add to Report</span> on a chat chart
            to add one.
          </p>
        ) : (
          <ReportViewPanels
            reportId={reportId}
            items={data.items}
            viewMode={viewMode}
          />
        )}
      </div>
    </div>
  )
}
