"use client"

import { useEffect, useRef, useState } from "react"
import { toast } from "sonner"

import { insertMention, mentionToken } from "@/components/composer-mentions"
import {
  askModeForDocuments,
  isCsvAskReady,
  isPdfAskReady,
  pdfStatusLabel,
} from "@/features/documents/lib/document-readiness"
import type { Document } from "@/features/documents/types"

function attachmentSyncKey(
  conversationId: string | null,
  documents: Document[]
): string {
  const ids = documents
    .map(
      (d) =>
        `${d.id}:${d.columns_configured_at || ""}:${d.profile?.rag_status || ""}`
    )
    .join("|")
  return `${conversationId || "new"}::${ids}`
}

export function usePromptComposerAttachments({
  conversationId,
  attachedDocumentsProp,
  value,
  setValue,
  inputRef,
  onDocumentsChange,
}: {
  conversationId: string | null
  attachedDocumentsProp: Document[]
  value: string
  setValue: (value: string) => void
  inputRef: React.RefObject<HTMLInputElement | null>
  onDocumentsChange?: (documents: Document[]) => void
}) {
  const [attachedDocuments, setAttachedDocuments] = useState<Document[]>(
    attachedDocumentsProp
  )
  const [reviewOpen, setReviewOpen] = useState(false)
  const [reviewDocument, setReviewDocument] = useState<Document | null>(null)
  const lastSyncKey = useRef(
    attachmentSyncKey(conversationId, attachedDocumentsProp)
  )

  useEffect(() => {
    const nextKey = attachmentSyncKey(conversationId, attachedDocumentsProp)
    if (nextKey === lastSyncKey.current) return
    lastSyncKey.current = nextKey
    setAttachedDocuments(attachedDocumentsProp)
  }, [conversationId, attachedDocumentsProp])

  function syncDocuments(next: Document[]) {
    lastSyncKey.current = attachmentSyncKey(conversationId, next)
    setAttachedDocuments(next)
    onDocumentsChange?.(next)
  }

  function upsertDocument(document: Document, { mention = true } = {}) {
    const without = attachedDocuments.filter((d) => d.id !== document.id)
    const next = [...without, document]
    syncDocuments(next)
    if (!mention) return
    const caret = inputRef.current?.selectionStart ?? value.length
    const { nextValue, nextCaret } = insertMention(
      value,
      mentionToken(document.filename),
      caret
    )
    setValue(nextValue)
    requestAnimationFrame(() => {
      inputRef.current?.focus()
      inputRef.current?.setSelectionRange(nextCaret, nextCaret)
    })
  }

  function openColumnReview(document: Document) {
    setReviewDocument(document)
    setReviewOpen(true)
  }

  function handleSelectDocument(document: Document) {
    const fileType = document.file_type?.toLowerCase()
    if (fileType !== "csv" && fileType !== "pdf") {
      toast.error("Only CSV and PDF files are supported for Q&A right now.")
      return
    }
    if (attachedDocuments.some((d) => d.id === document.id)) {
      toast.message("Already attached", { description: document.filename })
      return
    }
    const currentMode = askModeForDocuments(attachedDocuments)
    if (
      currentMode !== "empty" &&
      currentMode !== fileType &&
      currentMode !== "unsupported"
    ) {
      toast.error("Attach either CSV or PDF files — mixing is not supported yet.")
      return
    }
    if (fileType === "csv") {
      if (!isCsvAskReady(document)) {
        openColumnReview(document)
        return
      }
      upsertDocument(document)
      return
    }
    if (!isPdfAskReady(document)) {
      toast.message(pdfStatusLabel(document), {
        description: document.filename,
      })
      return
    }
    upsertDocument(document)
  }

  return {
    attachedDocuments,
    reviewOpen,
    setReviewOpen,
    reviewDocument,
    setReviewDocument,
    syncDocuments,
    upsertDocument,
    openColumnReview,
    handleSelectDocument,
  }
}
