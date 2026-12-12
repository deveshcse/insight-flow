"use client"

import Link from "next/link"
import { useState } from "react"
import { toast } from "sonner"

import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import {
  useCreateSchedule,
  useDataSource,
  useDataSourceSchema,
  useDeleteSchedule,
  useRunScheduleNow,
  useScheduleRuns,
  useSchedules,
  useSuggestQuestions,
  useTestDataSource,
} from "@/features/data-sources/hooks/use-data-sources"
import type { ReportScheduleCreatePayload } from "@/features/data-sources/types"

type DataSourceDetailProps = { dataSourceId: string }

export function DataSourceDetail({ dataSourceId }: DataSourceDetailProps) {
  const { data: source, isLoading } = useDataSource(dataSourceId)
  const testSource = useTestDataSource(dataSourceId)
  const [loadSchema, setLoadSchema] = useState(false)
  const schemaQuery = useDataSourceSchema(dataSourceId, loadSchema)
  const { data: schedules = [] } = useSchedules(dataSourceId)
  const createSchedule = useCreateSchedule(dataSourceId)
  const deleteSchedule = useDeleteSchedule(dataSourceId)
  const runNow = useRunScheduleNow(dataSourceId)
  const suggest = useSuggestQuestions(dataSourceId)

  const [name, setName] = useState("Weekly digest")
  const [frequency, setFrequency] =
    useState<ReportScheduleCreatePayload["frequency"]>("weekly")
  const [timeUtc, setTimeUtc] = useState("09:00")
  const [weekday, setWeekday] = useState(0)
  const [dayOfMonth, setDayOfMonth] = useState(1)
  const [questionsText, setQuestionsText] = useState("")

  if (isLoading || !source) {
    return <p className="p-6 text-sm text-muted-foreground">Loading…</p>
  }

  const saveSchedule = (event: React.FormEvent) => {
    event.preventDefault()
    const questions = questionsText
      .split("\n")
      .map((line) => line.trim())
      .filter(Boolean)
      .map((question) => ({ question }))
    if (!questions.length) {
      toast.error("Add at least one question")
      return
    }
    createSchedule.mutate(
      {
        name: name.trim(),
        frequency,
        time_utc: timeUtc,
        weekday: frequency === "weekly" ? weekday : null,
        day_of_month: frequency === "monthly" ? dayOfMonth : null,
        enabled: true,
        questions,
      },
      {
        onSuccess: () => toast.success("Schedule created"),
        onError: () => toast.error("Could not create schedule"),
      }
    )
  }

  return (
    <div className="mx-auto flex w-full max-w-3xl flex-col gap-8 p-6">
      <div>
        <Link href="/app/data-sources" className="text-sm text-muted-foreground">
          ← Data sources
        </Link>
        <h1 className="mt-2 text-2xl font-semibold tracking-tight">{source.name}</h1>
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
        <form onSubmit={saveSchedule} className="grid gap-3">
          <div className="grid gap-1.5">
            <Label htmlFor="sched-name">Name</Label>
            <Input id="sched-name" value={name} onChange={(e) => setName(e.target.value)} />
          </div>
          <div className="grid gap-1.5">
            <Label htmlFor="freq">Frequency</Label>
            <select
              id="freq"
              className="h-9 rounded-md border border-input bg-background px-3 text-sm"
              value={frequency}
              onChange={(e) =>
                setFrequency(e.target.value as ReportScheduleCreatePayload["frequency"])
              }
            >
              <option value="daily">Daily</option>
              <option value="weekly">Weekly</option>
              <option value="monthly">Monthly</option>
            </select>
          </div>
          <div className="grid gap-1.5">
            <Label htmlFor="time">Time (UTC HH:MM)</Label>
            <Input id="time" value={timeUtc} onChange={(e) => setTimeUtc(e.target.value)} />
          </div>
          {frequency === "weekly" ? (
            <div className="grid gap-1.5">
              <Label htmlFor="weekday">Weekday (0=Mon … 6=Sun)</Label>
              <Input
                id="weekday"
                type="number"
                min={0}
                max={6}
                value={weekday}
                onChange={(e) => setWeekday(Number(e.target.value))}
              />
            </div>
          ) : null}
          {frequency === "monthly" ? (
            <div className="grid gap-1.5">
              <Label htmlFor="dom">Day of month (1–28)</Label>
              <Input
                id="dom"
                type="number"
                min={1}
                max={28}
                value={dayOfMonth}
                onChange={(e) => setDayOfMonth(Number(e.target.value))}
              />
            </div>
          ) : null}
          <div className="grid gap-1.5">
            <div className="flex items-center justify-between gap-2">
              <Label htmlFor="questions">Questions (one per line)</Label>
              <Button
                type="button"
                size="sm"
                variant="ghost"
                disabled={suggest.isPending}
                onClick={() =>
                  suggest.mutate(undefined, {
                    onSuccess: (data) => {
                      setQuestionsText(data.questions.join("\n"))
                      toast.success("Suggested questions added")
                    },
                    onError: () => toast.error("Suggest failed"),
                  })
                }
              >
                Suggest
              </Button>
            </div>
            <textarea
              id="questions"
              className="min-h-28 rounded-md border border-input bg-background p-3 text-sm"
              value={questionsText}
              onChange={(e) => setQuestionsText(e.target.value)}
            />
          </div>
          <Button type="submit" disabled={createSchedule.isPending}>
            Create schedule
          </Button>
        </form>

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
  )
}

function ScheduleRow({
  scheduleId,
  name,
  summary,
  nextRun,
  onDelete,
  onRun,
  running,
}: {
  scheduleId: string
  name: string
  summary: string
  nextRun: string | null
  onDelete: () => void
  onRun: () => void
  running: boolean
}) {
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
          <Button type="button" size="sm" variant="outline" disabled={running} onClick={onRun}>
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
