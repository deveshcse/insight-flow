"use client"

import { useRef, useState } from "react"
import {
  FileIcon,
  GrabIcon,
  LoaderCircleIcon,
  PaperclipIcon,
  Trash2Icon,
  UploadIcon,
} from "lucide-react"

import { Button } from "@/components/ui/button"
import {
  Popover,
  PopoverContent,
  PopoverDescription,
  PopoverHeader,
  PopoverTitle,
  PopoverTrigger,
} from "@/components/ui/popover"
import { ScrollArea } from "@/components/ui/scroll-area"
import {
  useDeleteDocument,
  useDocuments,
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

function mentionToken(filename: string) {
  return filename.includes(" ") ? `@"${filename}"` : `@${filename}`
}

type DocumentAttachmentPickerProps = {
  onSelect: (mention: string) => void
}

export function DocumentAttachmentPicker({
  onSelect,
}: DocumentAttachmentPickerProps) {
  const [open, setOpen] = useState(false)
  const fileInputRef = useRef<HTMLInputElement>(null)
  const { data: documents = [], isLoading, isError } = useDocuments(open)
  const upload = useUploadDocument()
  const remove = useDeleteDocument()

  function handleSelect(document: Document) {
    onSelect(mentionToken(document.filename))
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
      <PopoverContent align="start" side="top" className="w-80 gap-3 p-3">
        <PopoverHeader className="gap-0.5 px-1">
          <PopoverTitle>Documents</PopoverTitle>
          <PopoverDescription>
            Select a file to mention it in your prompt.
          </PopoverDescription>
        </PopoverHeader>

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
                const deleting = remove.isPending && remove.variables === document.id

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
                          {[document.file_type?.toUpperCase(), sizeLabel]
                            .filter(Boolean)
                            .join(" · ") || "Document"}
                        </p>
                      </div>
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
                  </li>
                )
              })}
            </ul>
          )}
        </ScrollArea>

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
          Upload document
        </Button>
      </PopoverContent>
    </Popover>
  )
}
