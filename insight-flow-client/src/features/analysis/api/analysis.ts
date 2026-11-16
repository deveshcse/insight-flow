import { apiClient } from "@/lib/api-client"

import type {
  AskRequest,
  AskResponse,
  Conversation,
  ConversationDetail,
} from "@/features/analysis/types"

export async function askQuestion(payload: AskRequest): Promise<AskResponse> {
  const { data } = await apiClient.post<AskResponse>("/analysis/ask", payload)
  return data
}

export async function listConversations(): Promise<Conversation[]> {
  const { data } = await apiClient.get<Conversation[]>("/analysis/conversations")
  return data
}

export async function getConversation(
  conversationId: string
): Promise<ConversationDetail> {
  const { data } = await apiClient.get<ConversationDetail>(
    `/analysis/conversations/${conversationId}`
  )
  return data
}
