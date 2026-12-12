"use client"

import { useState } from "react"
import { toast } from "sonner"

import { Button } from "@/components/ui/button"
import { ScheduleForm } from "@/features/data-sources/components/schedule-form"
import { ScheduleRow } from "@/features/data-sources/components/schedule-row"
import {
  useDeleteSchedule,
  useRunScheduleNow,
  useSchedules,
} from "@/features/data-sources/hooks/use-data-sources"

type DataSourceSchedulesSectionProps = {
  dataSourceId: string
}

export function DataSourceSchedulesSection({
  dataSourceId,
}: DataSourceSchedulesSectionProps) {
  const { data: schedules = [], isLoading } = useSchedules(dataSourceId)
  const deleteSchedule = useDeleteSchedule(dataSourceId)
  const runNow = useRunScheduleNow(dataSourceId)
  const [showCreateForm, setShowCreateForm] = useState(false)

  return (
    <section className="grid gap-6">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="text-lg font-medium">Schedules (UTC)</h2>
          <p className="mt-1 text-sm text-muted-foreground">
            Each run creates a new report from your questions.
          </p>
        </div>
        <Button
          type="button"
          size="sm"
          variant={showCreateForm ? "outline" : "default"}
          onClick={() => setShowCreateForm((open) => !open)}
        >
          {showCreateForm ? "Hide form" : "New schedule"}
        </Button>
      </div>

      <div
        className={
          showCreateForm
            ? "grid gap-8 lg:grid-cols-[minmax(18rem,24rem)_minmax(0,1fr)] lg:items-start lg:gap-12"
            : "grid gap-4"
        }
      >
        {showCreateForm ? (
          <div className="grid gap-3 lg:border-r lg:border-border/60 lg:pr-8">
            <h3 className="text-sm font-medium">Create schedule</h3>
            <ScheduleForm dataSourceId={dataSourceId} />
          </div>
        ) : null}

        <div className="grid min-w-0 gap-4">
          <h3 className="text-sm font-medium">Existing</h3>
          {isLoading ? (
            <p className="text-sm text-muted-foreground">Loading schedules…</p>
          ) : schedules.length === 0 ? (
            <p className="text-sm text-muted-foreground">
              No schedules yet. Create one to generate recurring reports.
            </p>
          ) : (
            schedules.map((schedule) => (
              <ScheduleRow
                key={schedule.id}
                scheduleId={schedule.id}
                name={schedule.name}
                summary={`${schedule.frequency} @ ${schedule.time_utc} UTC`}
                nextRun={schedule.next_run_at}
                onDelete={() =>
                  deleteSchedule.mutate(schedule.id, {
                    onSuccess: () => toast.success("Schedule deleted"),
                  })
                }
                onRun={() =>
                  runNow.mutate(schedule.id, {
                    onSuccess: (run) =>
                      toast.success(
                        run.report_id
                          ? "Report generated"
                          : run.error || "Run finished"
                      ),
                    onError: () => toast.error("Run failed"),
                  })
                }
                running={runNow.isPending}
              />
            ))
          )}
        </div>
      </div>
    </section>
  )
}
