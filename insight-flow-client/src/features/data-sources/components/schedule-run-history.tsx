"use client"

import Link from "next/link"

import { DataSourceLoading } from "@/features/data-sources/components/data-source-loading"
import { formatScheduleInstantUtc } from "@/features/data-sources/format-schedule-instant"
import { useScheduleRuns } from "@/features/data-sources/hooks/use-data-sources"

type ScheduleRunHistoryProps = {
  scheduleId: string
  enabled: boolean
}

export function ScheduleRunHistory({
  scheduleId,
  enabled,
}: ScheduleRunHistoryProps) {
  const {
    data: runs = [],
    isLoading: runsLoading,
    isError: runsError,
  } = useScheduleRuns(scheduleId, enabled)

  if (!enabled) return null

  if (runsLoading) {
    return (
      <DataSourceLoading
        label="Loading runs…"
        size="sm"
        className="justify-start py-1"
      />
    )
  }

  if (runsError) {
    return (
      <p className="text-xs text-destructive">Could not load run history.</p>
    )
  }

  if (runs.length === 0) {
    return <p className="text-xs text-muted-foreground">No runs yet.</p>
  }

  return (
    <ul className="space-y-1 text-xs text-muted-foreground">
      {runs.slice(0, 5).map((run) => {
        const startedLabel = formatScheduleInstantUtc(run.started_at)
        return (
          <li key={run.id}>
            {run.status}
            {startedLabel ? ` · ${startedLabel}` : null}
            {run.report_id ? (
              <>
                {" · "}
                <Link
                  className="underline"
                  href={`/app/reports/${run.report_id}`}
                >
                  open report
                </Link>
              </>
            ) : null}
            {run.error ? (
              <span className="text-destructive">{` · ${run.error}`}</span>
            ) : null}
          </li>
        )
      })}
    </ul>
  )
}
