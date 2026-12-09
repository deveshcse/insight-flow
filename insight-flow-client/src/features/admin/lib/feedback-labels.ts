import {
  FEEDBACK_REASON_OPTIONS,
  FEEDBACK_STATUS_OPTIONS,
  type FeedbackStatus,
} from "@/features/feedback/types"

export function feedbackReasonLabel(reason: string) {
  return (
    FEEDBACK_REASON_OPTIONS.find((option) => option.value === reason)?.label ??
    reason
  )
}

export function feedbackStatusLabel(status: string) {
  return (
    FEEDBACK_STATUS_OPTIONS.find((option) => option.value === status)?.label ??
    status
  )
}

export function feedbackStatusVariant(
  status: FeedbackStatus
): "default" | "secondary" | "outline" {
  if (status === "reviewed") return "default"
  if (status === "ignored") return "outline"
  return "secondary"
}

export function truncateFeedbackText(
  text: string | null | undefined,
  max = 80
) {
  const value = (text || "").trim()
  if (!value) return "—"
  if (value.length <= max) return value
  return `${value.slice(0, max - 1)}…`
}

export function formatFeedbackWhen(iso: string) {
  const date = new Date(iso)
  if (Number.isNaN(date.getTime())) return "—"
  return date.toLocaleString(undefined, {
    year: "numeric",
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  })
}
