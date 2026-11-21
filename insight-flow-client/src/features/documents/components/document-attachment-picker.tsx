"use client"

import { useRef, useState } from "react"
import {
  FileIcon,
  LoaderCircleIcon,
  PaperclipIcon,
  Trash2Icon,
  UploadIcon,
} from "lucide-react"

import {
  Attachment,
  AttachmentContent,
  AttachmentDescription,
  AttachmentMedia,
  AttachmentTitle,
} from "@/components/ui/attachment"
import { Button } from "@/components/ui/button"
import {
  Popover,
  PopoverContent,
  PopoverDescription,
  PopoverHeader,
  PopoverTitle,
  PopoverTrigger,
} from "@/components/ui/popover"
import { Progress } from "@/components/ui/progress"
import { ScrollArea } from "@/components/ui/scroll-area"
import {
  useDeleteDocument,
  useDocuments,
  useUploadDocument,
} from "@/features/documents/hooks/use-documents"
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

type DocumentAttachmentPickerProps = {
  onSelect: (document: Document) => void
}

export function DocumentAttachmentPicker({
  onSelect,
}: DocumentAttachmentPickerProps) {
  const [open, setOpen] = useState(false)
  const fileInputRef = useRef<HTMLInputElement>(null)
  const { data: documents = [], isLoading, isError } = useDocuments(open, {
    refetchWhileIndexing: true,
  })
  const upload = useUploadDocument()
  const remove = useDeleteDocument()

  function handleSelect(document: Document) {
    onSelect(document)
    setOpen(false)
  }

  function handleUpload(files: FileList | null) {
    const file = files?.[0]
    if (!file) return
    upload.mutate(file, {
      onSuccess: () => {
        if (fileInputRef.current) fileInputRef.current.value = ""
      },
    })
  }

  return (
    <Popover open={open} onOpenChange={setOpen}>
      <PopoverTrigger asChild>
        <Button type="button" variant="ghost" size="icon" aria-label="Attach document">
          <PaperclipIcon />
        </Button>
      </PopoverTrigger>
      <PopoverContent
        align="start"
        side="top"
        className="w-[min(100vw-2rem,28rem)] gap-3 overflow-visible p-3 sm:w-lg"
      >
        <PopoverHeader className="gap-0.5 px-1">
          <PopoverTitle>Documents</PopoverTitle>
          <PopoverDescription>
            Select a ready CSV or PDF to attach, or delete uploads you no longer
            need.
          </PopoverDescription>
        </PopoverHeader>

        {upload.isPending && upload.variables ? (
          <Attachment state="uploading" className="w-full max-w-none">
            <AttachmentMedia>
              <FileIcon />
            </AttachmentMedia>
            <AttachmentContent>
              <AttachmentTitle>{upload.variables.name}</AttachmentTitle>
              <AttachmentDescription>
                {upload.progress >= 100
                  ? "Finishing…"
                  : `Uploading · ${formatBytes(upload.variables.size) ?? "file"} · ${upload.progress}%`}
              </AttachmentDescription>
              <Progress
                value={upload.progress}
                className="mt-2"
                aria-label={`Upload progress for ${upload.variables.name}`}
              />
            </AttachmentContent>
          </Attachment>
        ) : null}

        {!(upload.isPending && documents.length === 0 && !isLoading && !isError) ? (
          <ScrollArea className="h-56">
            {isLoading ? (
              <div className="flex h-40 items-center justify-center text-muted-foreground">
                <LoaderCircleIcon className="size-5 animate-spin" />
              </div>
            ) : isError ? (
              <p className="px-2 py-8 text-center text-sm text-destructive">
                Could not load documents.
              </p>
            ) : documents.length === 0 ? (
              <p className="px-2 py-8 text-center text-sm text-muted-foreground">
                No documents uploaded yet.
              </p>
            ) : (
              <ul className="flex flex-col gap-1 pe-3">
                {documents.map((document) => {
                  const sizeLabel = formatBytes(document.size_bytes)
                  const deleting =
                    remove.isPending && remove.variables === document.id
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
                      className="grid grid-cols-[minmax(0,1fr)_auto] items-center gap-2 rounded-md border border-transparent px-1 py-1 hover:border-border hover:bg-muted/60"
                    >
                      <button
                        type="button"
                        className={cn(
                          "flex min-w-0 items-center gap-2 rounded-md px-1 py-1.5 text-left outline-none",
                          "focus-visible:ring-2 focus-visible:ring-ring/50",
                          isPdf && !pdfReady && "opacity-80"
                        )}
                        onClick={() => handleSelect(document)}
                      >
                        <span className="flex size-8 shrink-0 items-center justify-center rounded-md bg-muted text-muted-foreground">
                          <FileIcon className="size-4" />
                        </span>
                        <span className="min-w-0 flex-1">
                          <span className="block truncate text-sm font-medium text-foreground">
                            {document.filename}
                          </span>
                          <span className="block truncate text-xs text-muted-foreground">
                            {[
                              document.file_type?.toUpperCase(),
                              sizeLabel,
                              statusLine,
                            ]
                              .filter(Boolean)
                              .join(" · ") || "Document"}
                          </span>
                        </span>
                      </button>
                      <Button
                        type="button"
                        variant="outline"
                        size="icon-sm"
                        className="shrink-0 border-destructive/30 text-destructive hover:bg-destructive/10 hover:text-destructive"
                        aria-label={`Delete ${document.filename}`}
                        title={`Delete ${document.filename}`}
                        disabled={deleting}
                        onClick={() => remove.mutate(document.id)}
                      >
                        {deleting ? (
                          <LoaderCircleIcon className="size-3.5 animate-spin" />
                        ) : (
                          <Trash2Icon className="size-3.5" />
                        )}
                      </Button>
                    </li>
                  )
                })}
              </ul>
            )}
          </ScrollArea>
        ) : null}

        <input
          ref={fileInputRef}
          type="file"
          accept=".csv,.xlsx,.xls,.pdf"
          className="sr-only"
          tabIndex={-1}
          onChange={(event) => handleUpload(event.target.files)}
        />
        <Button
          type="button"
          variant="outline"
          className="w-full"
          disabled={upload.isPending}
          onClick={() => fileInputRef.current?.click()}
        >
          {upload.isPending ? (
            <LoaderCircleIcon className="animate-spin" />
          ) : (
            <UploadIcon />
          )}
          {upload.isPending
            ? upload.progress >= 100
              ? "Finishing…"
              : `Uploading ${upload.progress}%`
            : "Upload document"}
        </Button>
      </PopoverContent>
    </Popover>
  )
}
