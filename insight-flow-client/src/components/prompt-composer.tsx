"use client"

import { useEffect, useRef, useState, type FormEvent } from "react"
import {
  ArrowRightIcon,
  Columns3Icon,
  LoaderCircleIcon,
  SquareIcon,
  XIcon,
} from "lucide-react"
import { toast } from "sonner"

import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { DocumentAttachmentPicker } from "@/features/documents/components/document-attachment-picker"
import { DocumentColumnReviewSheet } from "@/features/documents/components/document-column-review-sheet"
import type { Document } from "@/features/documents/types"

function insertMention(value: string, mention: string, caret: number | null) {
  const at = caret ?? value.length
  const before = value.slice(0, at)
  const after = value.slice(at)
  const needsLeadingSpace = before.length > 0 && !/\s$/.test(before)
  const needsTrailingSpace = after.length > 0 && !/^\s/.test(after)
  const token = `${needsLeadingSpace ? " " : ""}${mention}${needsTrailingSpace ? " " : ""}`
  return {
    nextValue: `${before}${token}${after}`,
    nextCaret: before.length + token.length,
  }
}

function mentionToken(filename: string) {
  return filename.includes(" ") ? `@"${filename}"` : `@${filename}`
}

type PromptComposerProps = {
  conversationId?: string | null
  attachedDocuments?: Document[]
  isRunning?: boolean
  statusLabel?: string | null
  onDocumentsChange?: (documents: Document[]) => void
  onAsk: (payload: {
    question: string
    documents: Document[]
  }) => Promise<void> | void
  onStop?: () => void
}

export function PromptComposer({
  conversationId = null,
  attachedDocuments: attachedDocumentsProp,
  isRunning = false,
  statusLabel = null,
  onDocumentsChange,
  onAsk,
  onStop,
}: PromptComposerProps) {
  const [value, setValue] = useState("")
  const [attachedDocuments, setAttachedDocuments] = useState<Document[]>(
    attachedDocumentsProp || []
  )
  const [reviewOpen, setReviewOpen] = useState(false)
  const [reviewDocument, setReviewDocument] = useState<Document | null>(null)
  const inputRef = useRef<HTMLInputElement>(null)

  // Keep composer chips in sync with the shell (conversation hydrate + local edits).
  useEffect(() => {
    setAttachedDocuments(attachedDocumentsProp || [])
  }, [conversationId, attachedDocumentsProp])

  function syncDocuments(next: Document[]) {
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
    if (document.file_type?.toLowerCase() !== "csv") {
      toast.error("CSV Q&A currently supports CSV files only.")
      return
    }
    if (attachedDocuments.some((d) => d.id === document.id)) {
      toast.message("Already attached", {
        description: document.filename,
      })
      return
    }
    if (!document.columns_configured_at) {
      openColumnReview(document)
      return
    }
    upsertDocument(document)
  }

  function handleColumnsSaved(document: Document) {
    upsertDocument(document)
    setReviewDocument(document)
  }

  function removeDocument(documentId: string) {
    syncDocuments(attachedDocuments.filter((d) => d.id !== documentId))
  }

  function clearDocuments() {
    syncDocuments([])
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const question = value.trim()
    if (!question || isRunning) return

    const configured = attachedDocuments.filter(
      (d) =>
        d.file_type?.toLowerCase() === "csv" && Boolean(d.columns_configured_at)
    )
    if (!configured.length) {
      toast.error("Attach at least one configured CSV before asking.")
      const pending = attachedDocuments.find((d) => !d.columns_configured_at)
      if (pending) openColumnReview(pending)
      return
    }

    setValue("")
    await onAsk({ question, documents: configured })
  }

  return (
    <>
      <form className="flex w-full flex-col gap-2" onSubmit={handleSubmit}>
        {attachedDocuments.length > 0 ? (
          <div className="flex flex-wrap items-center gap-2 px-1 text-xs text-muted-foreground">
            <span className="shrink-0">Analyzing</span>
            {attachedDocuments.map((document) => (
              <span
                key={document.id}
                className="inline-flex max-w-full items-center gap-1 rounded-md border border-border bg-muted/40 px-2 py-0.5 text-foreground"
              >
                <span className="truncate font-medium">{document.filename}</span>
                {document.file_type?.toLowerCase() === "csv" ? (
                  <Button
                    type="button"
                    variant="ghost"
                    size="sm"
                    className="h-5 px-1"
                    onClick={() => openColumnReview(document)}
                    aria-label={`Edit columns for ${document.filename}`}
                  >
                    <Columns3Icon className="size-3.5" />
                  </Button>
                ) : null}
                <Button
                  type="button"
                  variant="ghost"
                  size="icon-sm"
                  className="size-5"
                  aria-label={`Remove ${document.filename}`}
                  onClick={() => removeDocument(document.id)}
                >
                  <XIcon className="size-3.5" />
                </Button>
              </span>
            ))}
            {attachedDocuments.length > 1 ? (
              <Button
                type="button"
                variant="ghost"
                size="sm"
                className="h-6 px-2"
                onClick={clearDocuments}
              >
                Clear all
              </Button>
            ) : null}
            {isRunning && statusLabel ? (
              <span className="ms-auto truncate shimmer">{statusLabel}</span>
            ) : null}
          </div>
        ) : isRunning && statusLabel ? (
          <div className="px-1 text-xs text-muted-foreground">
            <span className="shimmer">{statusLabel}</span>
          </div>
        ) : null}
        <div className="flex w-full items-center gap-2 rounded-xl border border-input bg-background p-2 shadow-xs">
          <DocumentAttachmentPicker onSelect={handleSelectDocument} />
          <Input
            ref={inputRef}
            type="text"
            value={value}
            onChange={(event) => setValue(event.target.value)}
            placeholder="Ask a question about your CSV…"
            className="border-0 shadow-none focus-visible:ring-0"
            aria-label="Prompt"
            disabled={isRunning}
          />
          {isRunning && onStop ? (
            <Button
              type="button"
              size="icon"
              variant="destructive"
              aria-label="Stop agents"
              onClick={onStop}
            >
              <SquareIcon className="size-3.5 fill-current" />
            </Button>
          ) : (
            <Button
              type="submit"
              size="icon"
              aria-label="Submit"
              disabled={isRunning || !value.trim()}
            >
              {isRunning ? (
                <LoaderCircleIcon className="animate-spin" />
              ) : (
                <ArrowRightIcon />
              )}
            </Button>
          )}
        </div>
      </form>

      <DocumentColumnReviewSheet
        open={reviewOpen}
        document={reviewDocument}
        onOpenChange={setReviewOpen}
        onSaved={handleColumnsSaved}
      />
    </>
  )
}
