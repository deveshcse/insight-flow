import { apiClient } from "@/lib/api-client"

import type { AskRequest, AskResponse } from "@/features/analysis/types"

export async function askQuestion(payload: AskRequest): Promise<AskResponse> {
  const { data } = await apiClient.post<AskResponse>("/analysis/ask", payload)
  return data
}
