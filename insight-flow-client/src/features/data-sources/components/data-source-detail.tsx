"use client"

import Link from "next/link"
import { useState } from "react"
import { toast } from "sonner"

import { Button } from "@/components/ui/button"
import { ScheduleForm } from "@/features/data-sources/components/schedule-form"
import { ScheduleRow } from "@/features/data-sources/components/schedule-row"
import {
  useDataSource,
  useDataSourceSchema,
  useDeleteSchedule,
  useRunScheduleNow,
  useSchedules,
  useTestDataSource,
} from "@/features/data-sources/hooks/use-data-sources"

type DataSourceDetailProps = { dataSourceId: string }

export function DataSourceDetail({ dataSourceId }: DataSourceDetailProps) {
  const { data: source, isLoading } = useDataSource(dataSourceId)
  const testSource = useTestDataSource(dataSourceId)
  const [loadSchema, setLoadSchema] = useState(false)
  const schemaQuery = useDataSourceSchema(dataSourceId, loadSchema)
  const { data: schedules = [] } = useSchedules(dataSourceId)
  const deleteSchedule = useDeleteSchedule(dataSourceId)
  const runNow = useRunScheduleNow(dataSourceId)

  if (isLoading || !source) {
    return (
      <div className="h-full min-h-0 overflow-y-auto">
        <p className="p-6 text-sm text-muted-foreground">Loading…</p>
      </div>
    )
  }

  return (
    <div className="h-full min-h-0 overflow-y-auto">
      <div className="mx-auto flex w-full max-w-3xl flex-col gap-8 p-6">
        <div>
          <Link
            href="/app/data-sources"
            className="text-sm text-muted-foreground"
          >
            ← Data sources
          </Link>
          <h1 className="mt-2 text-2xl font-semibold tracking-tight">
            {source.name}
          </h1>
          <p className="mt-1 text-sm text-muted-foreground">
            {source.username}@{source.host}:{source.port}/{source.database_name}
          </p>
          <div className="mt-4 flex flex-wrap gap-2">
            <Button
              type="button"
              size="sm"
              variant="outline"
              disabled={testSource.isPending}
              onClick={() =>
                testSource.mutate(undefined, {
                  onSuccess: (result) =>
                    toast[result.ok ? "success" : "error"](
                      result.ok
                        ? `Connected · ${result.server_version || "ok"}`
                        : result.detail || "Connection failed"
                    ),
                })
              }
            >
              Test connection
            </Button>
            <Button
              type="button"
              size="sm"
              variant="outline"
              onClick={() => setLoadSchema(true)}
            >
              Load schema
            </Button>
          </div>
        </div>

        {loadSchema ? (
          <section className="grid gap-2">
            <h2 className="text-sm font-medium">Schema</h2>
            {schemaQuery.isLoading ? (
              <p className="text-sm text-muted-foreground">Loading schema…</p>
            ) : (
              (schemaQuery.data?.tables || []).map((table) => (
                <div key={table.name} className="text-sm">
                  <p className="font-medium">{table.name}</p>
                  <p className="text-muted-foreground">
                    {table.columns.map((c) => c.name).join(", ")}
                  </p>
                </div>
              ))
            )}
          </section>
        ) : null}

        <section className="grid gap-4 border-t border-border/60 pt-6">
          <h2 className="text-lg font-medium">Schedules (UTC)</h2>
          <ScheduleForm dataSourceId={dataSourceId} />
          <div className="grid gap-4">
            {schedules.map((schedule) => (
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
            ))}
          </div>
        </section>
      </div>
    </div>
  )
}
