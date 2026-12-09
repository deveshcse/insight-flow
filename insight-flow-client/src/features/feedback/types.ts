export type FeedbackReason =
  | "wrong_answer"
  | "hallucination"
  | "unclear"
  | "chart_wrong"
  | "other"

export const FEEDBACK_REASON_OPTIONS: {
  value: FeedbackReason
  label: string
}[] = [
  { value: "wrong_answer", label: "Wrong answer" },
  { value: "hallucination", label: "Made things up" },
  { value: "unclear", label: "Unclear / unhelpful" },
  { value: "chart_wrong", label: "Chart looks wrong" },
  { value: "other", label: "Other" },
]

export type AnswerFeedbackCreate = {
  conversation_id: string
  message_id: string
  reason: FeedbackReason
  reason_text?: string | null
  comment?: string | null
  question_snapshot?: string | null
}

export type AnswerFeedbackPublic = {
  id: string
  conversation_id: string
  message_id: string
  reason: string
  reason_text: string | null
  comment: string | null
  created_at: string
}

export type AdminFeedbackRow = {
  id: string
  user_id: string
  user_email: string
  user_name: string | null
  conversation_id: string
  message_id: string
  reason: string
  reason_text: string | null
  comment: string | null
  answer_snapshot: string
  question_snapshot: string | null
  created_at: string
}

export type AdminFeedbackListResponse = {
  items: AdminFeedbackRow[]
}
