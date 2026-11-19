import { apiClient } from "@/lib/api-client"

import type {
  AskRequest,
  AskResponse,
  Conversation,
  ConversationDetail,
  LlmOptionsResponse,
  SuggestionsResponse,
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

export async function fetchSuggestions(
  documentId: string
): Promise<SuggestionsResponse> {
  const { data } = await apiClient.post<SuggestionsResponse>(
    "/analysis/suggestions",
    { document_id: documentId }
  )
  return data
}

export async function fetchLlmOptions(): Promise<LlmOptionsResponse> {
  const { data } = await apiClient.get<LlmOptionsResponse>(
    "/analysis/llm-options"
  )
  return data
}
