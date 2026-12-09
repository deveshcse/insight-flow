import { apiClient } from "@/lib/api-client"
import type { AdminFeedbackListResponse } from "@/features/feedback/types"

export async function listAdminFeedback(): Promise<AdminFeedbackListResponse> {
  const { data } =
    await apiClient.get<AdminFeedbackListResponse>("/admin/feedback")
  return data
}
