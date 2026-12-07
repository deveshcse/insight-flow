"use client"

import { useCallback, useMemo, useState } from "react"

import { documentsFromConversation } from "@/features/analysis/lib/conversation-documents"
import type { SharedConversationDetail } from "@/features/analysis/types"
import { useShareDocuments } from "@/features/documents/hooks/use-share-documents"
import type { Document } from "@/features/documents/types"

const EMPTY_DOCUMENTS: Document[] = []

/** Shared-chat attachments: conversation links + full share-document rows. */
export function useSharedChatAttachments(
  shareToken: string,
  conversation: SharedConversationDetail | undefined,
  allowAsk: boolean
) {
  const [userAttachments, setUserAttachments] = useState<Document[] | null>(
    null
  )
  const { data: shareDocuments } = useShareDocuments(shareToken, allowAsk, {
    refetchWhileIndexing: true,
  })

  const derivedAttachments = useMemo(() => {
    if (!conversation) return EMPTY_DOCUMENTS
    return documentsFromConversation(conversation, shareDocuments)
  }, [conversation, shareDocuments])

  const attachedDocuments =
    userAttachments !== null ? userAttachments : derivedAttachments

  const setAttachedDocuments = useCallback((documents: Document[]) => {
    setUserAttachments(documents)
  }, [])

  return {
    attachedDocuments,
    setAttachedDocuments,
  }
}
