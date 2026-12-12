"use client"

import Link from "next/link"
import { LoaderCircleIcon } from "lucide-react"

import { Button } from "@/components/ui/button"
import { DataSourceLoading } from "@/features/data-sources/components/data-source-loading"
import { useScheduleRuns } from "@/features/data-sources/hooks/use-data-sources"

type ScheduleRowProps = {
  scheduleId: string
  name: string
  summary: string
  nextRun: string | null
  onEdit: () => void
  onDelete: () => void
  onRun: () => void
  running: boolean
}

export function ScheduleRow({
  scheduleId,
  name,
  summary,
  nextRun,
  onEdit,
  onDelete,
  onRun,
  running,
}: ScheduleRowProps) {
  const {
    data: runs = [],
    isLoading: runsLoading,
    isError: runsError,
  } = useScheduleRuns(scheduleId)

  return (
    <div className="rounded-xl border border-border/60 px-4 py-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="min-w-0">
          <p className="font-medium">{name}</p>
          <p className="text-xs text-muted-foreground">
            {summary}
            {nextRun
              ? ` · next ${new Date(nextRun).toLocaleString()}`
              : ""}
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button
            type="button"
            size="sm"
            variant="outline"
            disabled={running}
            onClick={onRun}
          >
            {running ? <LoaderCircleIcon className="animate-spin" /> : null}
            Run now
          </Button>
          <Button
            type="button"
            size="sm"
            variant="outline"
            disabled={running}
            onClick={onEdit}
          >
            Edit
          </Button>
          <Button
            type="button"
            size="sm"
            variant="ghost"
            className="text-destructive hover:text-destructive"
            onClick={onDelete}
          >
            Delete
          </Button>
        </div>
      </div>

      <div className="mt-3">
        {runsLoading ? (
          <DataSourceLoading
            label="Loading runs…"
            size="sm"
            className="justify-start py-1"
          />
        ) : runsError ? (
          <p className="text-xs text-destructive">Could not load run history.</p>
        ) : runs.length === 0 ? (
          <p className="text-xs text-muted-foreground">No runs yet.</p>
        ) : (
          <ul className="space-y-1 text-xs text-muted-foreground">
            {runs.slice(0, 5).map((run) => (
              <li key={run.id}>
                {run.status}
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
            ))}
          </ul>
        )}
      </div>
    </div>
  )
}
