import { z } from "zod"

import type { FeedbackReason } from "@/features/feedback/types"

const feedbackReasonValues = [
  "wrong_answer",
  "hallucination",
  "unclear",
  "chart_wrong",
  "other",
] as const satisfies readonly FeedbackReason[]

export const answerFeedbackSchema = z
  .object({
    reason: z
      .enum(feedbackReasonValues)
      .nullable()
      .refine((value): value is FeedbackReason => value != null, {
        message: "Pick a reason",
      }),
    reason_text: z.string().max(500),
    comment: z.string().max(2000),
  })
  .superRefine((data, ctx) => {
    if (data.reason === "other" && !data.reason_text.trim()) {
      ctx.addIssue({
        code: "custom",
        message: "Describe the issue",
        path: ["reason_text"],
      })
    }
  })

export type AnswerFeedbackInput = z.input<typeof answerFeedbackSchema>
export type AnswerFeedbackValues = z.output<typeof answerFeedbackSchema>
