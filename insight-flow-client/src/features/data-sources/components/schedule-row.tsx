"use client"

import Link from "next/link"

import { Button } from "@/components/ui/button"
import { useScheduleRuns } from "@/features/data-sources/hooks/use-data-sources"

type ScheduleRowProps = {
  scheduleId: string
  name: string
  summary: string
  nextRun: string | null
  onDelete: () => void
  onRun: () => void
  running: boolean
}

export function ScheduleRow({
  scheduleId,
  name,
  summary,
  nextRun,
  onDelete,
  onRun,
  running,
}: ScheduleRowProps) {
  const { data: runs = [] } = useScheduleRuns(scheduleId)
  return (
    <div className="border-t border-border/50 pt-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <p className="font-medium">{name}</p>
          <p className="text-xs text-muted-foreground">
            {summary}
            {nextRun ? ` · next ${new Date(nextRun).toISOString()}` : ""}
          </p>
        </div>
        <div className="flex gap-2">
          <Button
            type="button"
            size="sm"
            variant="outline"
            disabled={running}
            onClick={onRun}
          >
            Run now
          </Button>
          <Button type="button" size="sm" variant="ghost" onClick={onDelete}>
            Delete
          </Button>
        </div>
      </div>
      <ul className="mt-2 space-y-1 text-xs text-muted-foreground">
        {runs.slice(0, 5).map((run) => (
          <li key={run.id}>
            {run.status}
            {run.report_id ? (
              <>
                {" · "}
                <Link className="underline" href={`/app/reports/${run.report_id}`}>
                  open report
                </Link>
              </>
            ) : null}
            {run.error ? ` · ${run.error}` : ""}
          </li>
        ))}
      </ul>
    </div>
  )
}
