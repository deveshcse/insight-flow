import type { QueryClient } from "@tanstack/react-query"

import { analysisKeys } from "@/features/analysis/api/query-keys"
import type {
  ChartSpec,
  ChatMessage,
  Conversation,
  ConversationDetail,
  SuggestedQuestion,
} from "@/features/analysis/types"

import { toConversationMessage } from "./helpers"
import type { RunResult } from "./types"

export function upsertConversationListEntry(
  queryClient: QueryClient,
  entry: Conversation
) {
  queryClient.setQueryData<Conversation[]>(
    analysisKeys.conversations(),
    (prev) => {
      const list = prev ? [...prev] : []
      const idx = list.findIndex((c) => c.id === entry.id)
      if (idx >= 0) {
        const merged = {
          ...list[idx],
          ...entry,
          title: list[idx].title || entry.title,
        }
        list.splice(idx, 1)
        return [merged, ...list]
      }
      return [entry, ...list]
    }
  )
}

export function seedConversationCache(args: {
  queryClient: QueryClient
  final: RunResult
  documentIds: string[]
  liveMessages: ChatMessage[]
  chartsFallback: ChartSpec[]
  nextQuestionFallback: SuggestedQuestion | null
  detailQueryKey?: readonly unknown[]
  skipListUpsert?: boolean
}) {
  const {
    queryClient,
    final,
    documentIds,
    liveMessages,
    chartsFallback,
    nextQuestionFallback,
    detailQueryKey,
    skipListUpsert = false,
  } = args
  const user = liveMessages.find((m) => m.role === "user")
  const reply = [...liveMessages].reverse().find((m) => m.role === "assistant")
  if (!user || !reply) return

  const primaryId = documentIds[0] || ""
  const now = new Date().toISOString()
  const title =
    user.content.length > 80
      ? `${user.content.slice(0, 77)}...`
      : user.content
  const seededMessages = [
    toConversationMessage(user),
    toConversationMessage({
      ...reply,
      charts: reply.charts?.length ? reply.charts : chartsFallback,
      nextQuestion: reply.nextQuestion ?? nextQuestionFallback,
    }),
  ]

  queryClient.setQueryData<ConversationDetail>(
    detailQueryKey ?? analysisKeys.conversation(final.conversationId),
    (prev) => {
      if (!prev) {
        return {
          id: final.conversationId,
          document_id: primaryId,
          title,
          thread_id: final.conversationId,
          created_at: now,
          updated_at: now,
          documents: documentIds.map((id) => ({
            id,
            filename: id,
          })),
          messages: seededMessages,
        }
      }
      const existingIds = new Set(prev.messages.map((m) => m.id))
      const appended = seededMessages.filter((m) => !existingIds.has(m.id))
      if (!appended.length) {
        return {
          ...prev,
          document_id: primaryId || prev.document_id,
          updated_at: now,
        }
      }
      return {
        ...prev,
        document_id: primaryId || prev.document_id,
        updated_at: now,
        messages: [...prev.messages, ...appended],
      }
    }
  )

  if (skipListUpsert) return

  upsertConversationListEntry(queryClient, {
    id: final.conversationId,
    document_id: primaryId,
    title,
    thread_id: final.conversationId,
    created_at: now,
    updated_at: now,
  })
}
