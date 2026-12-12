"use client"

import { toast } from "sonner"

import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import {
  useCreateSchedule,
  useSuggestQuestions,
} from "@/features/data-sources/hooks/use-data-sources"
import type { ReportScheduleCreatePayload } from "@/features/data-sources/types"
import { useState } from "react"

type ScheduleFormProps = { dataSourceId: string }

export function ScheduleForm({ dataSourceId }: ScheduleFormProps) {
  const createSchedule = useCreateSchedule(dataSourceId)
  const suggest = useSuggestQuestions(dataSourceId)
  const [name, setName] = useState("Weekly digest")
  const [frequency, setFrequency] =
    useState<ReportScheduleCreatePayload["frequency"]>("weekly")
  const [timeUtc, setTimeUtc] = useState("09:00")
  const [weekday, setWeekday] = useState(0)
  const [dayOfMonth, setDayOfMonth] = useState(1)
  const [questionsText, setQuestionsText] = useState("")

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
  )
}
