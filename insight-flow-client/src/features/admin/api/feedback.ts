import { apiClient } from "@/lib/api-client"
import type { ConversationDetail } from "@/features/analysis/types"
import type {
  AdminFeedbackListResponse,
  AdminFeedbackRow,
  FeedbackStatus,
} from "@/features/feedback/types"

export async function listAdminFeedback(): Promise<AdminFeedbackListResponse> {
  const { data } =
    await apiClient.get<AdminFeedbackListResponse>("/admin/feedback")
  return data
}

export async function getAdminFeedback(
  feedbackId: string
): Promise<AdminFeedbackRow> {
  const { data } = await apiClient.get<AdminFeedbackRow>(
    `/admin/feedback/${feedbackId}`
  )
  return data
}

export async function patchAdminFeedbackStatus(
  feedbackId: string,
  status: FeedbackStatus
): Promise<AdminFeedbackRow> {
  const { data } = await apiClient.patch<AdminFeedbackRow>(
    `/admin/feedback/${feedbackId}`,
    { status }
  )
  return data
}

export async function getAdminConversation(
  conversationId: string
): Promise<ConversationDetail> {
  const { data } = await apiClient.get<ConversationDetail>(
    `/admin/conversations/${conversationId}`
  )
  return data
}
