"use client"

import { useState } from "react"
import { PlusIcon } from "lucide-react"
import { toast } from "sonner"

import { Button } from "@/components/ui/button"
import { CreateScheduleDialog } from "@/features/data-sources/components/create-schedule-dialog"
import { DataSourceEmptyState } from "@/features/data-sources/components/data-source-empty-state"
import { DataSourceLoading } from "@/features/data-sources/components/data-source-loading"
import { DataSourceQueryError } from "@/features/data-sources/components/data-source-query-error"
import { DeleteScheduleDialog } from "@/features/data-sources/components/delete-schedule-dialog"
import { EditScheduleDialog } from "@/features/data-sources/components/edit-schedule-dialog"
import { ScheduleRow } from "@/features/data-sources/components/schedule-row"
import {
  useDeleteSchedule,
  useRunScheduleNow,
  useSchedules,
} from "@/features/data-sources/hooks/use-data-sources"
import type { ReportSchedule } from "@/features/data-sources/types"
import { apiErrorMessage } from "@/lib/api-error-message"

type DataSourceSchedulesSectionProps = {
  dataSourceId: string
}

export function DataSourceSchedulesSection({
  dataSourceId,
}: DataSourceSchedulesSectionProps) {
  const {
    data: schedules = [],
    isLoading,
    isError,
    error,
    refetch,
  } = useSchedules(dataSourceId)
  const deleteSchedule = useDeleteSchedule(dataSourceId)
  const runNow = useRunScheduleNow(dataSourceId)
  const [createOpen, setCreateOpen] = useState(false)
  const [editing, setEditing] = useState<ReportSchedule | null>(null)
  const [pendingDelete, setPendingDelete] = useState<{
    id: string
    name: string
  } | null>(null)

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

      <EditScheduleDialog
        dataSourceId={dataSourceId}
        schedule={editing}
        open={Boolean(editing)}
        onOpenChange={(open) => {
          if (!open) setEditing(null)
        }}
      />

      <DeleteScheduleDialog
        open={Boolean(pendingDelete)}
        name={pendingDelete?.name || ""}
        deleting={deleteSchedule.isPending}
        onOpenChange={(open) => {
          if (!open && !deleteSchedule.isPending) setPendingDelete(null)
        }}
        onConfirm={() => {
          if (!pendingDelete) return
          deleteSchedule.mutate(pendingDelete.id, {
            onSuccess: () => {
              toast.success("Schedule deleted")
              setPendingDelete(null)
            },
            onError: (err) =>
              toast.error(apiErrorMessage(err, "Could not delete schedule")),
          })
        }}
      />

      {isLoading ? (
        <DataSourceLoading label="Loading schedules…" />
      ) : isError ? (
        <DataSourceQueryError
          error={error}
          fallback="Could not load schedules."
          onRetry={() => void refetch()}
        />
      ) : schedules.length === 0 ? (
        <DataSourceEmptyState
          title="No schedules yet"
          description="Create a schedule to generate recurring reports from this database."
          action={
            <Button type="button" size="sm" onClick={() => setCreateOpen(true)}>
              <PlusIcon />
              New schedule
            </Button>
          }
        />
      ) : (
        <div className="grid gap-4">
          {schedules.map((schedule) => (
            <ScheduleRow
              key={schedule.id}
              scheduleId={schedule.id}
              name={schedule.name}
              summary={`${schedule.frequency} @ ${schedule.time_utc} UTC`}
              nextRun={schedule.next_run_at}
              onEdit={() => setEditing(schedule)}
              onDelete={() =>
                setPendingDelete({ id: schedule.id, name: schedule.name })
              }
              onRun={() =>
                runNow.mutate(schedule.id, {
                  onSuccess: (run) =>
                    toast.success(
                      run.report_id
                        ? "Report generated"
                        : run.error || "Run finished"
                    ),
                  onError: (err) =>
                    toast.error(apiErrorMessage(err, "Run failed")),
                })
              }
              running={runNow.isPending && runNow.variables === schedule.id}
            />
          ))}
        </div>
      )}
    </section>
  )
}
