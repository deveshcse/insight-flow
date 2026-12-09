"use client"

import { CheckIcon, LoaderCircleIcon } from "lucide-react"

import { reportHasChart } from "@/features/reports/lib/chart-membership"
import type { ReportSummary } from "@/features/reports/types"

type AddToReportListProps = {
  reports: ReportSummary[]
  busy: boolean
  pendingReportId: string | null
  messageId?: string | null
  chartId: string | null
  onAdd: (reportId: string, reportTitle: string) => void
}

export function AddToReportList({
  reports,
  busy,
  pendingReportId,
  messageId,
  chartId,
  onAdd,
}: AddToReportListProps) {
  return (
    <div className="flex max-h-56 flex-col gap-1 overflow-y-auto">
      {reports.map((report) => {
        const rowBusy = pendingReportId === report.id
        const alreadyAdded = reportHasChart(report, messageId, chartId)
        return (
          <button
            key={report.id}
            type="button"
            disabled={busy || alreadyAdded}
            className="flex items-center gap-2 rounded-md px-2 py-1.5 text-left text-xs hover:bg-muted disabled:opacity-50"
            onClick={() => onAdd(report.id, report.title)}
          >
            {rowBusy ? (
              <LoaderCircleIcon className="size-3.5 shrink-0 animate-spin" />
            ) : alreadyAdded ? (
              <CheckIcon className="size-3.5 shrink-0 text-muted-foreground" />
            ) : null}
            <span className="min-w-0 flex-1 truncate font-medium">
              {report.title}
            </span>
            {alreadyAdded ? (
              <span className="shrink-0 text-[10px] text-muted-foreground">
                Added
              </span>
            ) : null}
          </button>
        )
      })}
    </div>
  )
}
