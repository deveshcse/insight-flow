"use client"

import { useMutation } from "@tanstack/react-query"
import { isAxiosError } from "axios"
import { toast } from "sonner"

import { submitAnswerFeedback } from "@/features/feedback/api/feedback"
import type { AnswerFeedbackCreate } from "@/features/feedback/types"

export function isDuplicateFeedbackError(error: unknown): boolean {
  return isAxiosError(error) && error.response?.status === 409
}

export function useSubmitAnswerFeedback() {
  return useMutation({
    mutationFn: (payload: AnswerFeedbackCreate) =>
      submitAnswerFeedback(payload),
    onSuccess: () => {
      toast.success("Thanks — we got your feedback")
    },
    onError: (error) => {
      if (isDuplicateFeedbackError(error)) {
        toast.message("You already sent feedback for this answer")
        return
      }
      toast.error("Could not send feedback")
    },
  })
}
