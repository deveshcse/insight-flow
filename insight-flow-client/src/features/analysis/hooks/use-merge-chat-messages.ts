"use client"

import { useMemo } from "react"

import {
  chartsFromMeta,
  nextQuestionFromMeta,
} from "@/features/analysis/lib/chart-spec"
import { sourceDocumentFromMeta } from "@/features/analysis/lib/source-document"
import type {
  ChatMessage,
  ConversationMessage,
} from "@/features/analysis/types"

/** Merge persisted history with the in-flight AG-UI live messages. */
export function useMergeChatMessages(
  conversationId: string | null,
  conversationMessages: ConversationMessage[] | undefined,
  liveMessages: ChatMessage[]
): ChatMessage[] {
  return useMemo(() => {
    const historyMessages: ChatMessage[] = !conversationMessages
      ? []
      : conversationMessages
          .filter((m) => m.role === "user" || m.role === "assistant")
          .map((m) => {
            const code =
              m.role === "assistant" &&
              typeof m.meta?.explorer_code === "string"
                ? m.meta.explorer_code.trim() || null
                : null
            const source =
              m.role === "assistant"
                ? sourceDocumentFromMeta(m.meta)
                : { documentId: null, documentName: null }
            return {
              id: m.id,
              role: m.role as "user" | "assistant",
              content: m.content,
              charts:
                m.role === "assistant" ? chartsFromMeta(m.meta) : undefined,
              nextQuestion:
                m.role === "assistant" ? nextQuestionFromMeta(m.meta) : null,
              toolCode: code,
              sourceDocumentId: source.documentId,
              sourceDocumentName: source.documentName,
            }
          })

    if (!conversationId) return liveMessages
    if (liveMessages.length === 0) return historyMessages

    const liveIds = new Set(liveMessages.map((m) => m.id))
    return [
      ...historyMessages.filter((m) => !liveIds.has(m.id)),
      ...liveMessages,
    ]
  }, [conversationId, conversationMessages, liveMessages])
}
