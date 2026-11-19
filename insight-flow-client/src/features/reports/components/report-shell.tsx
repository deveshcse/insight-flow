"use client"

import { useEffect } from "react"
import Link from "next/link"
import { LoaderCircleIcon } from "lucide-react"

import { Button } from "@/components/ui/button"
import { Separator } from "@/components/ui/separator"
import { SidebarTrigger, useSidebar } from "@/components/ui/sidebar"
import { ReportLoading } from "@/features/reports/components/report-loading"
import { ReportViewPanels } from "@/features/reports/components/report-view-panels"
import { ReportViewToggle } from "@/features/reports/components/report-view-toggle"
import { useReport } from "@/features/reports/hooks/use-reports"
import { withInstantSidebar } from "@/features/reports/lib/sync-sidebar"
import {
  useReportUiStore,
  type ReportViewMode,
} from "@/features/reports/store"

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
  const headerTitle = isLoading
    ? "Loading…"
    : isError
      ? "Report"
      : title
  const hasItems = Boolean(data && data.items.length > 0)

  return (
    <div className="relative flex h-full min-h-0 flex-1 flex-col">
      <header className="flex h-14 shrink-0 items-center gap-2 border-b px-4">
        <SidebarTrigger className="-ms-1" />
        <Separator orientation="vertical" className="me-2 h-4" />
        <div className="flex min-w-0 flex-1 items-center gap-2">
          {isLoading ? (
            <LoaderCircleIcon className="size-3.5 shrink-0 animate-spin text-muted-foreground" />
          ) : null}
          <h1 className="min-w-0 truncate text-sm font-medium">{headerTitle}</h1>
          {!isLoading && isFetching && data ? (
            <LoaderCircleIcon className="size-3.5 shrink-0 animate-spin text-muted-foreground" />
          ) : null}
        </div>
        {hasItems ? (
          <ReportViewToggle mode={viewMode} onModeChange={onViewModeChange} />
        ) : null}
      </header>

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
