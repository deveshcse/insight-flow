"use client"

import { useAppQuery } from "@/hooks/use-app-query"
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
  return useAppQuery<Conversation[]>(() => ({
    queryKey: analysisKeys.conversations(),
    queryFn: listConversations,
    enabled,
    staleTime: 30_000,
  }))
}

export function useConversation(conversationId: string | null | undefined) {
  return useAppQuery<ConversationDetail>(() => ({
    queryKey: analysisKeys.conversation(conversationId || "none"),
    queryFn: () => getConversation(conversationId!),
    enabled: Boolean(conversationId),
    staleTime: 30_000,
  }))
}
