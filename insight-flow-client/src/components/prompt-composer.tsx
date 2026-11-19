"use client"

import { useEffect, useRef, useState, type FormEvent } from "react"
import {
  ArrowRightIcon,
  LoaderCircleIcon,
  SquareIcon,
} from "lucide-react"
import { toast } from "sonner"

import { ComposerAttachedFiles } from "@/components/composer-attached-files"
import {
  insertMention,
  mentionToken,
} from "@/components/composer-mentions"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { LlmModelSelect } from "@/features/analysis/components/llm-model-select"
import type { LlmChoice } from "@/features/analysis/lib/llm-preference"
import type { LlmOption } from "@/features/analysis/types"
import { DocumentAttachmentPicker } from "@/features/documents/components/document-attachment-picker"
import { DocumentColumnReviewSheet } from "@/features/documents/components/document-column-review-sheet"
import type { Document } from "@/features/documents/types"

type PromptComposerProps = {
  conversationId?: string | null
  attachedDocuments?: Document[]
  isRunning?: boolean
  statusLabel?: string | null
  llmOptions?: LlmOption[]
  llmChoice?: LlmChoice | null
  onLlmChange?: (choice: LlmChoice) => void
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
  llmOptions = [],
  llmChoice = null,
  onLlmChange,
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
      toast.message("Already attached", { description: document.filename })
      return
    }
    if (!document.columns_configured_at) {
      openColumnReview(document)
      return
    }
    upsertDocument(document)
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
      <form className="flex w-full flex-col gap-1.5" onSubmit={handleSubmit}>
        {isRunning && statusLabel ? (
          <p className="truncate px-1 text-xs text-muted-foreground">
            <span className="shimmer">{statusLabel}</span>
          </p>
        ) : null}
        <div className="flex w-full items-center gap-1 rounded-xl border border-input bg-background p-1.5 shadow-xs sm:gap-2 sm:p-2">
          <DocumentAttachmentPicker onSelect={handleSelectDocument} />
          <ComposerAttachedFiles
            documents={attachedDocuments}
            onEditColumns={openColumnReview}
            onRemove={(id) =>
              syncDocuments(attachedDocuments.filter((d) => d.id !== id))
            }
            onClearAll={() => syncDocuments([])}
          />
          <Input
            ref={inputRef}
            type="text"
            value={value}
            onChange={(event) => setValue(event.target.value)}
            placeholder="Ask a question about your CSV…"
            className="min-w-0 flex-1 border-0 shadow-none focus-visible:ring-0"
            aria-label="Prompt"
            disabled={isRunning}
          />
          {onLlmChange ? (
            <LlmModelSelect
              options={llmOptions}
              value={llmChoice}
              disabled={isRunning}
              onChange={onLlmChange}
            />
          ) : null}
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
        onSaved={(document) => {
          upsertDocument(document)
          setReviewDocument(document)
        }}
      />
    </>
  )
}
