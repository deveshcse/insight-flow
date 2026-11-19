"use client"

import Link from "next/link"
import { FileBarChartIcon, LoaderCircleIcon } from "lucide-react"

import { Separator } from "@/components/ui/separator"
import { SidebarTrigger } from "@/components/ui/sidebar"
import { ReportLoading } from "@/features/reports/components/report-loading"
import { useReports } from "@/features/reports/hooks/use-reports"

export function ReportsIndex() {
  const { data: reports = [], isLoading, isError, isFetching } = useReports()

  return (
    <div className="relative flex h-full min-h-0 flex-1 flex-col">
      <header className="flex h-14 shrink-0 items-center gap-2 border-b px-4">
        <SidebarTrigger className="-ms-1" />
        <Separator orientation="vertical" className="me-2 h-4" />
        <div className="flex min-w-0 flex-1 items-center gap-2">
          <h1 className="truncate text-sm font-medium">Reports</h1>
          {!isLoading && isFetching ? (
            <LoaderCircleIcon className="size-3.5 shrink-0 animate-spin text-muted-foreground" />
          ) : null}
        </div>
      </header>

      <div className="min-h-0 flex-1 overflow-y-auto">
        <div className="mx-auto flex w-full max-w-3xl flex-col gap-4 px-4 py-6">
          {isLoading ? (
            <ReportLoading label="Loading reports…" />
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
                    <p className="min-w-0 flex-1 truncate text-sm font-medium">
                      {report.title}
                    </p>
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>
    </div>
  )
}
