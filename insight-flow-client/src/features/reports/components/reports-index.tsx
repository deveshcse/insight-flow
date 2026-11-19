"use client"

import Link from "next/link"
import { FileBarChartIcon } from "lucide-react"

import { useReports } from "@/features/reports/hooks/use-reports"

export function ReportsIndex() {
  const { data: reports = [], isLoading, isError } = useReports()

  return (
    <div className="mx-auto flex w-full max-w-3xl flex-col gap-6 px-4 py-10">
      <div>
        <h1 className="text-xl font-semibold tracking-tight">Reports</h1>
        <p className="mt-1 text-sm text-muted-foreground">
          Save charts from chat into a report, then open one from the sidebar.
        </p>
      </div>

      {isLoading ? (
        <p className="text-sm text-muted-foreground">Loading…</p>
      ) : isError ? (
        <p className="text-sm text-destructive">Could not load reports.</p>
      ) : reports.length === 0 ? (
        <p className="rounded-xl border border-dashed border-border px-4 py-10 text-center text-sm text-muted-foreground">
          No reports yet. Add a chart from chat with{" "}
          <span className="font-medium">Add to Report</span>.
        </p>
      ) : (
        <ul className="flex flex-col gap-2">
          {reports.map((report) => (
            <li key={report.id}>
              <Link
                href={`/app/reports/${report.id}`}
                className="flex items-center gap-3 rounded-xl border border-border/70 bg-background px-3 py-3 hover:bg-muted/40"
              >
                <FileBarChartIcon className="size-4 text-muted-foreground" />
                <div className="min-w-0 flex-1">
                  <p className="truncate text-sm font-medium">{report.title}</p>
                  <p className="text-xs text-muted-foreground">
                    {report.item_count} chart
                    {report.item_count === 1 ? "" : "s"}
                  </p>
                </div>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
