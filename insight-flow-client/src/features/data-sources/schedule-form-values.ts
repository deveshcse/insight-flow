import {
  scheduleQuestionsPayload,
  type ScheduleFormInput,
} from "@/features/data-sources/schemas"
import type {
  ReportSchedule,
  ReportScheduleCreatePayload,
} from "@/features/data-sources/types"

export function scheduleToFormInput(
  schedule: ReportSchedule
): ScheduleFormInput {
  const frequency =
    schedule.frequency === "daily" ||
    schedule.frequency === "weekly" ||
    schedule.frequency === "monthly"
      ? schedule.frequency
      : "weekly"
  const questions = [...schedule.questions]
    .sort((a, b) => a.position - b.position)
    .map((q) => ({ text: q.question }))
  return {
    name: schedule.name,
    frequency,
    time_utc: schedule.time_utc,
    weekday: schedule.weekday ?? 0,
    day_of_month: schedule.day_of_month ?? 1,
    questions: questions.length > 0 ? questions : [{ text: "" }],
  }
}

export function buildScheduleWritePayload(
  values: ScheduleFormInput,
  enabled = true
): ReportScheduleCreatePayload {
  return {
    name: values.name,
    frequency: values.frequency,
    time_utc: values.time_utc,
    weekday: values.frequency === "weekly" ? values.weekday : null,
    day_of_month:
      values.frequency === "monthly" ? values.day_of_month : null,
    enabled,
    questions: scheduleQuestionsPayload(values.questions),
  }
}
