"use client"

import { memo, useRef, useState, type FormEvent } from "react"
import { ArrowRightIcon, LoaderCircleIcon, SquareIcon } from "lucide-react"
import { toast } from "sonner"

import { ComposerAttachedFiles } from "@/components/composer-attached-files"
import { usePromptComposerAttachments } from "@/components/use-prompt-composer-attachments"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { LlmModelSelect } from "@/features/analysis/components/llm-model-select"
import type { LlmChoice } from "@/features/analysis/lib/llm-preference"
import type { LlmOption } from "@/features/analysis/types"
import { DocumentAttachmentPicker } from "@/features/documents/components/document-attachment-picker"
import { DocumentColumnReviewSheet } from "@/features/documents/components/document-column-review-sheet"
import {
  askModeForDocuments,
  isDocumentAskReady,
} from "@/features/documents/lib/document-readiness"
import type { Document } from "@/features/documents/types"

type PromptComposerProps = {
  conversationId?: string | null
  attachedDocuments?: Document[]
  isRunning?: boolean
  statusLabel?: string | null
  llmOptions?: LlmOption[]
  llmChoice?: LlmChoice | null
  /** Hide picker / remove / column edit (view-only surfaces). */
  attachmentsLocked?: boolean
  onLlmChange?: (choice: LlmChoice) => void
  onDocumentsChange?: (documents: Document[]) => void
  onAsk: (payload: {
    question: string
    documents: Document[]
  }) => Promise<void> | void
  onStop?: () => void
}

function PromptComposerInner({
  conversationId = null,
  attachedDocuments: attachedDocumentsProp = [],
  isRunning = false,
  statusLabel = null,
  llmOptions = [],
  llmChoice = null,
  attachmentsLocked = false,
  onLlmChange,
  onDocumentsChange,
  onAsk,
  onStop,
}: PromptComposerProps) {
  const [value, setValue] = useState("")
  const inputRef = useRef<HTMLInputElement>(null)
  const attachments = usePromptComposerAttachments({
    conversationId,
    attachedDocumentsProp,
    value,
    setValue,
    inputRef,
    onDocumentsChange,
  })

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const question = value.trim()
    if (!question || isRunning) return

    const ready = attachments.attachedDocuments.filter(isDocumentAskReady)
    const mode = askModeForDocuments(ready)
    if (!ready.length || mode === "empty") {
      toast.error("Attach at least one ready CSV or PDF before asking.")
      const pendingCsv = attachments.attachedDocuments.find(
        (d) =>
          d.file_type?.toLowerCase() === "csv" && !d.columns_configured_at
      )
      if (pendingCsv) attachments.openColumnReview(pendingCsv)
      return
    }
    if (mode === "mixed") {
      toast.error("Ask with either CSV or PDF files — not both yet.")
      return
    }

    setValue("")
    await onAsk({ question, documents: ready })
  }

  return (
    <>
      <form className="flex w-full flex-col gap-1.5" onSubmit={handleSubmit}>
        {isRunning && statusLabel ? (
          <p className="text-muted-foreground truncate px-1 text-xs">
            <span className="shimmer">{statusLabel}</span>
          </p>
        ) : null}
        <div
          data-tour="ask-composer"
          className="border-input bg-background flex w-full items-center gap-1 rounded-xl border p-1.5 shadow-xs sm:gap-2 sm:p-2"
        >
          {attachmentsLocked ? null : (
            <DocumentAttachmentPicker
              onSelect={attachments.handleSelectDocument}
            />
          )}
          <ComposerAttachedFiles
            documents={attachments.attachedDocuments}
            onEditColumns={
              attachmentsLocked ? undefined : attachments.openColumnReview
            }
            onRemove={
              attachmentsLocked
                ? undefined
                : (id) =>
                    attachments.syncDocuments(
                      attachments.attachedDocuments.filter((d) => d.id !== id)
                    )
            }
            onClearAll={
              attachmentsLocked
                ? undefined
                : () => attachments.syncDocuments([])
            }
          />
          <Input
            ref={inputRef}
            type="text"
            value={value}
            onChange={(event) => setValue(event.target.value)}
            placeholder={
              attachmentsLocked
                ? "Ask a follow-up about this shared chat…"
                : "Ask about your CSV or PDF…"
            }
            className="min-w-0 flex-1 border-0 shadow-none focus-visible:ring-0"
            aria-label="Prompt"
            disabled={isRunning}
          />
          {!attachmentsLocked && onLlmChange ? (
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
        open={attachments.reviewOpen}
        document={attachments.reviewDocument}
        onOpenChange={attachments.setReviewOpen}
        onSaved={(document) => {
          attachments.upsertDocument(document)
          attachments.setReviewDocument(document)
        }}
      />
    </>
  )
}

export const PromptComposer = memo(PromptComposerInner)
