"use client"

import {
  FileIcon,
  LoaderCircleIcon,
  Trash2Icon,
} from "lucide-react"

import { Button } from "@/components/ui/button"
import {
  isCsvAskReady,
  isPdfAskReady,
  pdfStatusLabel,
} from "@/features/documents/lib/document-readiness"
import type { Document } from "@/features/documents/types"
import { cn } from "@/lib/utils"

function formatBytes(size: number | null) {
  if (size == null || size <= 0) return null
  if (size < 1024) return `${size} B`
  if (size < 1024 * 1024) return `${(size / 1024).toFixed(1)} KB`
  return `${(size / (1024 * 1024)).toFixed(1)} MB`
}

type DocumentAttachmentListProps = {
  documents: Document[]
  deletingId: string | null
  canDelete: boolean
  onSelect: (document: Document) => void
  onDelete?: (documentId: string) => void
}

export function DocumentAttachmentList({
  documents,
  deletingId,
  canDelete,
  onSelect,
  onDelete,
}: DocumentAttachmentListProps) {
  return (
    <ul className="flex flex-col gap-1 pe-3">
      {documents.map((document) => {
        const sizeLabel = formatBytes(document.size_bytes)
        const deleting = deletingId === document.id
        const isCsv = document.file_type?.toLowerCase() === "csv"
        const isPdf = document.file_type?.toLowerCase() === "pdf"
        const configured = isCsvAskReady(document)
        const pdfReady = isPdfAskReady(document)
        const usedCount = document.columns?.filter(
          (column) => !column.is_ignored
        ).length
        const ignoredCount = document.columns?.filter(
          (column) => column.is_ignored
        ).length
        const statusLine = isCsv
          ? configured
            ? `${usedCount ?? 0} cols${
                ignoredCount ? ` · ${ignoredCount} ignored` : ""
              }`
            : "Needs column review"
          : isPdf
            ? pdfStatusLabel(document)
            : null

        return (
          <li
            key={document.id}
            className={cn(
              "grid items-center gap-2 rounded-md border border-transparent px-1 py-1 hover:border-border hover:bg-muted/60",
              canDelete ? "grid-cols-[minmax(0,1fr)_auto]" : "grid-cols-1"
            )}
          >
            <button
              type="button"
              className={cn(
                "flex min-w-0 items-center gap-2 rounded-md px-1 py-1.5 text-left outline-none",
                "focus-visible:ring-2 focus-visible:ring-ring/50",
                isPdf && !pdfReady && "opacity-80"
              )}
              onClick={() => onSelect(document)}
            >
              <span className="flex size-8 shrink-0 items-center justify-center rounded-md bg-muted text-muted-foreground">
                <FileIcon className="size-4" />
              </span>
              <span className="min-w-0 flex-1">
                <span className="block truncate text-sm font-medium text-foreground">
                  {document.filename}
                </span>
                <span className="block truncate text-xs text-muted-foreground">
                  {[document.file_type?.toUpperCase(), sizeLabel, statusLine]
                    .filter(Boolean)
                    .join(" · ") || "Document"}
                </span>
              </span>
            </button>
            {canDelete && onDelete ? (
              <Button
                type="button"
                variant="outline"
                size="icon-sm"
                className="shrink-0 border-destructive/30 text-destructive hover:bg-destructive/10 hover:text-destructive"
                aria-label={`Delete ${document.filename}`}
                title={`Delete ${document.filename}`}
                disabled={deleting}
                onClick={() => onDelete(document.id)}
              >
                {deleting ? (
                  <LoaderCircleIcon className="size-3.5 animate-spin" />
                ) : (
                  <Trash2Icon className="size-3.5" />
                )}
              </Button>
            ) : null}
          </li>
        )
      })}
    </ul>
  )
}

export { formatBytes }
