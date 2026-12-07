"use client"

import { Columns3Icon, FileSpreadsheetIcon, XIcon } from "lucide-react"

import { Button } from "@/components/ui/button"
import {
  Popover,
  PopoverContent,
  PopoverDescription,
  PopoverHeader,
  PopoverTitle,
  PopoverTrigger,
} from "@/components/ui/popover"
import {
  Tooltip,
  TooltipContent,
  TooltipTrigger,
} from "@/components/ui/tooltip"
import type { Document } from "@/features/documents/types"

type ComposerAttachedFilesProps = {
  documents: Document[]
  onEditColumns?: (document: Document) => void
  onRemove?: (documentId: string) => void
  onClearAll?: () => void
}

export function ComposerAttachedFiles({
  documents,
  onEditColumns,
  onRemove,
  onClearAll,
}: ComposerAttachedFilesProps) {
  if (!documents.length) return null

  const primary = documents[0]
  const count = documents.length
  const tip =
    count === 1
      ? primary.filename
      : `${primary.filename} +${count - 1} more`

  return (
    <Popover>
      <Tooltip>
        <TooltipTrigger asChild>
          <PopoverTrigger asChild>
            <Button
              type="button"
              variant="ghost"
              size="icon"
              aria-label={`Attached files: ${tip}`}
              className="relative text-muted-foreground"
            >
              <FileSpreadsheetIcon />
              <span className="absolute -inset-e-0.5 -top-0.5 flex size-4 items-center justify-center rounded-full bg-primary text-[10px] font-medium text-primary-foreground">
                {count}
              </span>
            </Button>
          </PopoverTrigger>
        </TooltipTrigger>
        <TooltipContent side="top">{tip}</TooltipContent>
      </Tooltip>
      <PopoverContent
        align="start"
        side="top"
        className="w-[min(100vw-2rem,22rem)] gap-2 p-3"
      >
        <PopoverHeader className="gap-0.5 px-0.5">
          <PopoverTitle>Attached</PopoverTitle>
          <PopoverDescription>
            Files used for the next question.
          </PopoverDescription>
        </PopoverHeader>
        <ul className="flex flex-col gap-1">
          {documents.map((document) => (
            <li
              key={document.id}
              className="flex min-w-0 items-center gap-1 rounded-md border border-border/70 bg-muted/30 px-2 py-1.5"
            >
              <span className="min-w-0 flex-1 truncate text-sm font-medium">
                {document.filename}
              </span>
              {onEditColumns &&
              document.file_type?.toLowerCase() === "csv" ? (
                <Button
                  type="button"
                  variant="ghost"
                  size="icon-sm"
                  className="size-7"
                  onClick={() => onEditColumns(document)}
                  aria-label={`Edit columns for ${document.filename}`}
                >
                  <Columns3Icon className="size-3.5" />
                </Button>
              ) : null}
              {onRemove ? (
                <Button
                  type="button"
                  variant="ghost"
                  size="icon-sm"
                  className="size-7"
                  aria-label={`Remove ${document.filename}`}
                  onClick={() => onRemove(document.id)}
                >
                  <XIcon className="size-3.5" />
                </Button>
              ) : null}
            </li>
          ))}
        </ul>
        {count > 1 && onClearAll ? (
          <Button
            type="button"
            variant="ghost"
            size="sm"
            className="h-7 self-start px-2"
            onClick={onClearAll}
          >
            Clear all
          </Button>
        ) : null}
      </PopoverContent>
    </Popover>
  )
}
