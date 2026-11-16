"use client"

import { useRef, useState } from "react"
import {
  ChartColumnIcon,
  FileIcon,
  GrabIcon,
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
import { DocumentProfileSummary } from "@/features/documents/components/document-profile-summary"
import {
  useDeleteDocument,
  useDocuments,
  useProfileDocument,
  useUploadDocument,
} from "@/features/documents/hooks/use-documents"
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
  const [expandedId, setExpandedId] = useState<string | null>(null)
  const fileInputRef = useRef<HTMLInputElement>(null)
  const { data: documents = [], isLoading, isError } = useDocuments(open)
  const upload = useUploadDocument()
  const profile = useProfileDocument()
  const remove = useDeleteDocument()

  function handleSelect(document: Document) {
    onSelect(document)
    setOpen(false)
  }

  function handleUpload(files: FileList | null) {
    const file = files?.[0]
    if (!file) return
    upload.mutate(file, {
      onSuccess: (document) => {
        if (fileInputRef.current) fileInputRef.current.value = ""
        if (document.profile) setExpandedId(document.id)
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
      <PopoverContent align="start" side="top" className="w-80 gap-3 p-3">
        <PopoverHeader className="gap-0.5 px-1">
          <PopoverTitle>Documents</PopoverTitle>
          <PopoverDescription>
            Select a file to mention it in your prompt. CSV uploads are profiled
            automatically.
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
                  ? "Processing…"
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
              <ul className="flex flex-col gap-1 pr-3">
                {documents.map((document) => {
                  const sizeLabel = formatBytes(document.size_bytes)
                  const deleting =
                    remove.isPending && remove.variables === document.id
                  const profiling =
                    profile.isPending && profile.variables === document.id
                  const isCsv = document.file_type?.toLowerCase() === "csv"
                  const expanded = expandedId === document.id

                  return (
                    <li key={document.id}>
                      <div
                        role="button"
                        tabIndex={0}
                        className={cn(
                          "group flex w-full items-center gap-2 rounded-md px-2 py-2 text-left outline-none",
                          "hover:bg-muted focus-visible:bg-muted focus-visible:ring-2 focus-visible:ring-ring/50",
                          "cursor-grab active:cursor-grabbing"
                        )}
                        onClick={() => handleSelect(document)}
                        onKeyDown={(event) => {
                          if (event.key === "Enter" || event.key === " ") {
                            event.preventDefault()
                            handleSelect(document)
                          }
                        }}
                      >
                        <span className="relative flex size-8 shrink-0 items-center justify-center rounded-md bg-muted text-muted-foreground">
                          <FileIcon className="size-4 transition-opacity group-hover:opacity-0" />
                          <GrabIcon className="absolute size-4 opacity-0 transition-opacity group-hover:opacity-100" />
                        </span>
                        <div className="min-w-0 flex-1">
                          <p className="truncate text-sm font-medium">
                            {document.filename}
                          </p>
                          <p className="truncate text-xs text-muted-foreground">
                            {[
                              document.file_type?.toUpperCase(),
                              sizeLabel,
                              document.profile
                                ? `${document.profile.row_count}×${document.profile.column_count}`
                                : null,
                            ]
                              .filter(Boolean)
                              .join(" · ") || "Document"}
                          </p>
                        </div>
                        {isCsv ? (
                          <Button
                            type="button"
                            variant="ghost"
                            size="icon-sm"
                            className="shrink-0 text-muted-foreground"
                            aria-label={
                              document.profile
                                ? `Toggle profile for ${document.filename}`
                                : `Profile ${document.filename}`
                            }
                            disabled={profiling}
                            onClick={(event) => {
                              event.stopPropagation()
                              if (document.profile) {
                                setExpandedId(expanded ? null : document.id)
                                return
                              }
                              profile.mutate(document.id, {
                                onSuccess: () => setExpandedId(document.id),
                              })
                            }}
                          >
                            {profiling ? (
                              <LoaderCircleIcon className="animate-spin" />
                            ) : (
                              <ChartColumnIcon />
                            )}
                          </Button>
                        ) : null}
                        <Button
                          type="button"
                          variant="ghost"
                          size="icon-sm"
                          className="shrink-0 text-muted-foreground hover:text-destructive"
                          aria-label={`Delete ${document.filename}`}
                          disabled={deleting}
                          onClick={(event) => {
                            event.stopPropagation()
                            remove.mutate(document.id)
                          }}
                        >
                          {deleting ? (
                            <LoaderCircleIcon className="animate-spin" />
                          ) : (
                            <Trash2Icon />
                          )}
                        </Button>
                      </div>
                      {expanded && document.profile ? (
                        <div className="px-2 pb-2">
                          <DocumentProfileSummary profile={document.profile} />
                        </div>
                      ) : null}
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
              ? "Processing…"
              : `Uploading ${upload.progress}%`
            : "Upload document"}
        </Button>
      </PopoverContent>
    </Popover>
  )
}
