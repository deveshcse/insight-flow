"use client"

import { useCallback, useMemo, useState } from "react"

import { useConversation } from "@/features/analysis/hooks/use-conversations"
import { documentsFromConversation } from "@/features/analysis/lib/conversation-documents"
import { useDocuments } from "@/features/documents/hooks/use-documents"
import type { Document } from "@/features/documents/types"

const EMPTY_DOCUMENTS: Document[] = []

/** Conversation-derived attachments with an optional local user override. */
export function useChatAttachments(conversationId: string | null) {
  const [userAttachments, setUserAttachments] = useState<Document[] | null>(
    null
  )
  const [attachmentsConversationId, setAttachmentsConversationId] = useState(
    conversationId
  )
  const { data: conversation, isLoading } = useConversation(conversationId)
  const { data: allDocuments } = useDocuments(Boolean(conversationId))

  if (conversationId !== attachmentsConversationId) {
    setAttachmentsConversationId(conversationId)
    setUserAttachments(null)
  }

  const derivedAttachments = useMemo(() => {
    if (!conversationId || !conversation) return EMPTY_DOCUMENTS
    return documentsFromConversation(conversation, allDocuments)
  }, [conversationId, conversation, allDocuments])

  const attachedDocuments =
    userAttachments !== null
      ? userAttachments
      : conversationId
        ? derivedAttachments
        : EMPTY_DOCUMENTS

  const setAttachedDocuments = useCallback((documents: Document[]) => {
    setUserAttachments(documents)
  }, [])

  return {
    conversation,
    isLoading,
    attachedDocuments,
    setAttachedDocuments,
  }
}
