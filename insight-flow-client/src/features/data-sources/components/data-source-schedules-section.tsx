"use client"

import { useState } from "react"
import { PlusIcon } from "lucide-react"
import { toast } from "sonner"

import { Button } from "@/components/ui/button"
import { CreateScheduleDialog } from "@/features/data-sources/components/create-schedule-dialog"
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
  const [createOpen, setCreateOpen] = useState(false)

  return (
    <section className="grid gap-6">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="text-lg font-medium">Schedules (UTC)</h2>
          <p className="mt-1 text-sm text-muted-foreground">
            Each run creates a new report from your questions.
          </p>
        </div>
        <Button type="button" size="sm" onClick={() => setCreateOpen(true)}>
          <PlusIcon />
          New schedule
        </Button>
      </div>

      <CreateScheduleDialog
        dataSourceId={dataSourceId}
        open={createOpen}
        onOpenChange={setCreateOpen}
      />

      <div className="grid gap-4">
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
    </section>
  )
}
