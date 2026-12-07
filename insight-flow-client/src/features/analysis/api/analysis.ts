import axios from "axios"

import { env } from "@/config/env"
import { apiClient } from "@/lib/api-client"

import type {
  AskRequest,
  AskResponse,
  Conversation,
  ConversationDetail,
  ConversationShareCreate,
  ConversationShareStatus,
  LlmOptionsResponse,
  SharedConversationDetail,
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

export async function createConversationShare(
  conversationId: string,
  allowAsk = true
): Promise<ConversationShareCreate> {
  const { data } = await apiClient.post<ConversationShareCreate>(
    `/analysis/conversations/${conversationId}/share`,
    {},
    { params: { allow_ask: allowAsk } }
  )
  return data
}

export async function getConversationShareStatus(
  conversationId: string
): Promise<ConversationShareStatus> {
  const { data } = await apiClient.get<ConversationShareStatus>(
    `/analysis/conversations/${conversationId}/share`
  )
  return data
}

export async function revokeConversationShare(
  conversationId: string
): Promise<void> {
  await apiClient.delete(`/analysis/conversations/${conversationId}/share`)
}

/** Public share fetch — no auth cookies / refresh dance. */
export async function getSharedConversation(
  token: string
): Promise<SharedConversationDetail> {
  const { data } = await axios.get<SharedConversationDetail>(
    `${env.NEXT_PUBLIC_API_URL}/analysis/share/${encodeURIComponent(token)}`
  )
  return data
}
