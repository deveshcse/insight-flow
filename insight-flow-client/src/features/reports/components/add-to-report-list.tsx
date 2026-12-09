"use client"

import { LoaderCircleIcon } from "lucide-react"

import type { ReportSummary } from "@/features/reports/types"

type AddToReportListProps = {
  reports: ReportSummary[]
  busy: boolean
  pendingReportId: string | null
  onAdd: (reportId: string, reportTitle: string) => void
}

export function AddToReportList({
  reports,
  busy,
  pendingReportId,
  onAdd,
}: AddToReportListProps) {
  return (
    <div className="flex max-h-56 flex-col gap-1 overflow-y-auto">
      {reports.map((report) => {
        const rowBusy = pendingReportId === report.id
        return (
          <button
            key={report.id}
            type="button"
            disabled={busy}
            className="flex items-center gap-2 rounded-md px-2 py-1.5 text-left text-xs hover:bg-muted disabled:opacity-50"
            onClick={() => onAdd(report.id, report.title)}
          >
            {rowBusy ? (
              <LoaderCircleIcon className="size-3.5 shrink-0 animate-spin" />
            ) : null}
            <span className="min-w-0 truncate font-medium">{report.title}</span>
          </button>
        )
      })}
    </div>
  )
}
