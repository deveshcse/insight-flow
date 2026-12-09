import { apiClient } from "@/lib/api-client"
import type {
  AnswerFeedbackCreate,
  AnswerFeedbackPublic,
} from "@/features/feedback/types"

export async function submitAnswerFeedback(
  payload: AnswerFeedbackCreate
): Promise<AnswerFeedbackPublic> {
  const { data } = await apiClient.post<AnswerFeedbackPublic>(
    "/feedback/responses",
    payload
  )
  return data
}
