"use client"

import { useState } from "react"
import { ChevronDownIcon, LoaderCircleIcon } from "lucide-react"

import { Button } from "@/components/ui/button"
import { ScheduleRunHistory } from "@/features/data-sources/components/schedule-run-history"
import { formatScheduleInstantUtc } from "@/features/data-sources/format-schedule-instant"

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
  const [runsOpen, setRunsOpen] = useState(false)
  const nextRunLabel = formatScheduleInstantUtc(nextRun)

  return (
    <div className="min-w-0 rounded-xl border border-border/60 px-3 py-3 sm:px-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="min-w-0">
          <p className="truncate font-medium">{name}</p>
          <p className="wrap-break-words text-xs text-muted-foreground">
            {summary}
            {nextRunLabel ? ` · next ${nextRunLabel}` : ""}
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

      <div className="mt-3 space-y-2">
        <Button
          type="button"
          size="sm"
          variant="ghost"
          className="h-7 px-2 text-xs text-muted-foreground"
          aria-expanded={runsOpen}
          onClick={() => setRunsOpen((open) => !open)}
        >
          <ChevronDownIcon
            className={
              runsOpen ? "size-3.5 rotate-180 transition" : "size-3.5 transition"
            }
          />
          {runsOpen ? "Hide runs" : "Show runs"}
        </Button>
        <ScheduleRunHistory scheduleId={scheduleId} enabled={runsOpen} />
      </div>
    </div>
  )
}
