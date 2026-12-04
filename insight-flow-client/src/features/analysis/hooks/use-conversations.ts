"use client"

import { useAuthenticatedQuery } from "@/hooks/use-authenticated-query"
import {
  getConversation,
  listConversations,
} from "@/features/analysis/api/analysis"
import { analysisKeys } from "@/features/analysis/api/query-keys"
import type {
  Conversation,
  ConversationDetail,
} from "@/features/analysis/types"

export function useConversations(enabled = true) {
  return useAuthenticatedQuery<Conversation[]>(() => ({
    queryKey: analysisKeys.conversations(),
    queryFn: listConversations,
    enabled,
    staleTime: 30_000,
  }))
}

export function useConversation(conversationId: string | null | undefined) {
  return useAuthenticatedQuery<ConversationDetail>(() => ({
    queryKey: analysisKeys.conversation(conversationId || "none"),
    queryFn: () => getConversation(conversationId!),
    enabled: Boolean(conversationId),
    staleTime: 30_000,
  }))
}
