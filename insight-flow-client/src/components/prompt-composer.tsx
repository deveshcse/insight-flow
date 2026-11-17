"use client"

import { useEffect, useRef, useState, type FormEvent } from "react"
import { ArrowRightIcon, Columns3Icon, LoaderCircleIcon, XIcon } from "lucide-react"
import { toast } from "sonner"

import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { DocumentAttachmentPicker } from "@/features/documents/components/document-attachment-picker"
import { DocumentColumnReviewSheet } from "@/features/documents/components/document-column-review-sheet"
import { useDocument } from "@/features/documents/hooks/use-documents"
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
  lockedDocumentId?: string | null
  isRunning?: boolean
  statusLabel?: string | null
  onDocumentChange?: (document: Document | null) => void
  onAsk: (payload: { question: string; document: Document }) => Promise<void> | void
}

export function PromptComposer({
  lockedDocumentId = null,
  isRunning = false,
  statusLabel = null,
  onDocumentChange,
  onAsk,
}: PromptComposerProps) {
  const [value, setValue] = useState("")
  const [selectedDocument, setSelectedDocument] = useState<Document | null>(null)
  const [reviewOpen, setReviewOpen] = useState(false)
  const [reviewDocument, setReviewDocument] = useState<Document | null>(null)
  const inputRef = useRef<HTMLInputElement>(null)
  const { data: lockedDocument } = useDocument(lockedDocumentId)

  useEffect(() => {
    if (!lockedDocument) return
    setSelectedDocument(lockedDocument)
    onDocumentChange?.(lockedDocument)
    if (
      lockedDocument.file_type?.toLowerCase() === "csv" &&
      !lockedDocument.columns_configured_at
    ) {
      setReviewDocument(lockedDocument)
      setReviewOpen(true)
    }
  }, [lockedDocument, onDocumentChange])

  function applySelectedDocument(document: Document, { mention = true } = {}) {
    setSelectedDocument(document)
    onDocumentChange?.(document)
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
    if (lockedDocumentId && document.id !== lockedDocumentId) {
      toast.error("This conversation is locked to its original CSV.")
      return
    }
    if (document.file_type?.toLowerCase() !== "csv") {
      applySelectedDocument(document)
      return
    }
    if (!document.columns_configured_at) {
      setSelectedDocument(null)
      onDocumentChange?.(null)
      openColumnReview(document)
      return
    }
    applySelectedDocument(document)
  }

  function handleColumnsSaved(document: Document) {
    applySelectedDocument(document)
    setReviewDocument(document)
  }

  function clearDocument() {
    setSelectedDocument(null)
    onDocumentChange?.(null)
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const question = value.trim()
    if (!question || isRunning) return
    if (!selectedDocument) {
      toast.error("Select a CSV document before asking.")
      return
    }
    if (selectedDocument.file_type?.toLowerCase() !== "csv") {
      toast.error("CSV Q&A currently supports CSV files only.")
      return
    }
    if (!selectedDocument.columns_configured_at) {
      toast.error("Review and save columns before asking.")
      openColumnReview(selectedDocument)
      return
    }

    setValue("")
    await onAsk({ question, document: selectedDocument })
  }

  return (
    <>
      <form className="flex w-full flex-col gap-2" onSubmit={handleSubmit}>
        {selectedDocument ? (
          <div className="flex items-center gap-2 px-1 text-xs text-muted-foreground">
            <span>
              Analyzing{" "}
              <span className="font-medium text-foreground">
                {selectedDocument.filename}
              </span>
            </span>
            {selectedDocument.file_type?.toLowerCase() === "csv" ? (
              <Button
                type="button"
                variant="ghost"
                size="sm"
                className="h-6 px-2"
                onClick={() => openColumnReview(selectedDocument)}
              >
                <Columns3Icon />
                Edit columns
              </Button>
            ) : null}
            {!lockedDocumentId ? (
              <Button
                type="button"
                variant="ghost"
                size="icon-sm"
                aria-label="Clear selected document"
                onClick={clearDocument}
              >
                <XIcon />
              </Button>
            ) : null}
            {isRunning && statusLabel ? (
              <span className="ms-auto truncate shimmer">{statusLabel}</span>
            ) : null}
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
