"use client"

import { useRef, useState } from "react"
import {
  FileIcon,
  LoaderCircleIcon,
  PaperclipIcon,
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
  DocumentAttachmentList,
  formatBytes,
} from "@/features/documents/components/document-attachment-list"
import { useDocumentLibrary } from "@/features/documents/hooks/use-document-library"
import type { Document } from "@/features/documents/types"
import { useActiveTourStepId } from "@/features/product-tour/use-active-tour-step-id"
import { cn } from "@/lib/utils"

type DocumentAttachmentPickerProps = {
  onSelect: (document: Document) => void
}

export function DocumentAttachmentPicker({
  onSelect,
}: DocumentAttachmentPickerProps) {
  const [userOpen, setUserOpen] = useState(false)
  const fileInputRef = useRef<HTMLInputElement>(null)
  const tourForcesOpen = useActiveTourStepId() === "attach"
  const open = tourForcesOpen || userOpen
  const { documents, isLoading, isError, canDelete, upload, remove } =
    useDocumentLibrary(open)

  function handleSelect(document: Document) {
    onSelect(document)
    setUserOpen(false)
  }

  function handleUpload(files: FileList | null) {
    const file = files?.[0]
    if (!file) return
    upload.mutate(file, {
      onSuccess: (document) => {
        if (fileInputRef.current) fileInputRef.current.value = ""
        handleSelect(document)
      },
    })
  }

  return (
    <Popover
      open={open}
      onOpenChange={(next) => {
        if (tourForcesOpen && !next) return
        setUserOpen(next)
      }}
    >
      <PopoverTrigger asChild>
        <Button
          type="button"
          variant="ghost"
          size="icon"
          aria-label="Attach document"
          data-tour="attach-document"
        >
          <PaperclipIcon />
        </Button>
      </PopoverTrigger>
      <PopoverContent
        align="start"
        side="top"
        data-tour="attach-uploader"
        className={cn(
          "w-[min(100vw-2rem,28rem)] gap-3 overflow-visible p-3 sm:w-lg",
          tourForcesOpen && "z-70"
        )}
      >
        <PopoverHeader className="gap-0.5 px-1">
          <PopoverTitle>Documents</PopoverTitle>
          <PopoverDescription>
            {canDelete
              ? "Select a ready CSV or PDF to attach, or delete uploads you no longer need."
              : "Upload a CSV or PDF for this shared chat, or pick one already attached."}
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
              <DocumentAttachmentList
                documents={documents}
                deletingId={
                  remove?.isPending && remove.variables
                    ? remove.variables
                    : null
                }
                canDelete={canDelete}
                onSelect={handleSelect}
                onDelete={
                  remove ? (documentId) => remove.mutate(documentId) : undefined
                }
              />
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
