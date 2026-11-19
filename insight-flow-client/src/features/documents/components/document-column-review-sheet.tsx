"use client"

import { LoaderCircleIcon, RotateCcwIcon } from "lucide-react"

import { Button } from "@/components/ui/button"
import {
  Sheet,
  SheetContent,
  SheetDescription,
  SheetFooter,
  SheetHeader,
  SheetTitle,
} from "@/components/ui/sheet"
import { ColumnReviewColumnCard } from "@/features/documents/components/column-review-column-card"
import { ColumnReviewFileContext } from "@/features/documents/components/column-review-file-context"
import { useColumnReview } from "@/features/documents/hooks/use-column-review"
import type { Document } from "@/features/documents/types"

type DocumentColumnReviewSheetProps = {
  open: boolean
  document: Document | null
  onOpenChange: (open: boolean) => void
  onSaved: (document: Document) => void
}

export function DocumentColumnReviewSheet({
  open,
  document,
  onOpenChange,
  onSaved,
}: DocumentColumnReviewSheetProps) {
  return (
    <Sheet open={open} onOpenChange={onOpenChange}>
      {open && document ? (
        <ColumnReviewPanel
          key={document.id}
          document={document}
          onOpenChange={onOpenChange}
          onSaved={onSaved}
        />
      ) : null}
    </Sheet>
  )
}

type ColumnReviewPanelProps = {
  document: Document
  onOpenChange: (open: boolean) => void
  onSaved: (document: Document) => void
}

function ColumnReviewPanel({
  document,
  onOpenChange,
  onSaved,
}: ColumnReviewPanelProps) {
  const review = useColumnReview(document, onSaved, onOpenChange)

  return (
    <SheetContent
      side="right"
      className="w-full gap-0 overflow-hidden p-0 sm:max-w-3xl data-[side=right]:sm:max-w-3xl"
      showCloseButton
    >
      <SheetHeader className="shrink-0 border-b pr-12">
        <SheetTitle>Prepare data</SheetTitle>
        <SheetDescription className="wrap-break-words">
          Add file context, confirm columns, and choose how empty cells should
          be filled for {document.filename}. Agents analyze via pandas code —
          not a full table dump.
        </SheetDescription>
      </SheetHeader>

      <div className="flex shrink-0 items-center gap-2 border-b px-4 py-2 text-xs text-muted-foreground">
        <span className="min-w-0 flex-1 truncate">
          {review.isPreparing
            ? "Profiling structure + columns…"
            : `${review.usedCount} cols${
                review.ignoredCount
                  ? ` · ${review.ignoredCount} cols ignored`
                  : ""
              }`}
          {!review.isPreparing && review.profile
            ? ` · ${review.profile.row_count.toLocaleString()} rows`
            : null}
          {!review.isPreparing && review.profile?.file_profile?.analysis_status
            ? ` · ${review.profile.file_profile.analysis_status}`
            : null}
        </span>
        <Button
          type="button"
          variant="ghost"
          size="sm"
          className="shrink-0"
          disabled={review.prepare.isPending}
          onClick={review.handleReProfile}
        >
          {review.prepare.isPending ? (
            <LoaderCircleIcon className="animate-spin" />
          ) : (
            <RotateCcwIcon />
          )}
          Re-run
        </Button>
      </div>

      <div className="min-h-0 min-w-0 flex-1 overflow-x-hidden overflow-y-auto">
        {review.isPreparing ? (
          <div className="flex h-64 flex-col items-center justify-center gap-2 px-6 text-center text-sm text-muted-foreground">
            <LoaderCircleIcon className="size-6 animate-spin" />
            <p>
              Running structure detectors + a small sample profile, then column
              descriptions…
            </p>
            <p className="text-xs">Cached once and reused for every question.</p>
          </div>
        ) : review.prepare.isError && review.columns.length === 0 ? (
          <div className="flex h-64 flex-col items-center justify-center gap-3 px-6 text-center">
            <p className="text-sm text-destructive">
              Could not prepare columns for this file.
            </p>
            <Button type="button" variant="outline" onClick={review.handleReProfile}>
              Try again
            </Button>
          </div>
        ) : (
          <>
            <ColumnReviewFileContext
              userContext={review.userContext}
              onUserContextChange={review.setUserContext}
              profile={review.profile}
              ignoredRows={review.ignoredRows}
            />
            <ul className="box-border flex w-full min-w-0 flex-col gap-3 p-4">
              {review.columns.map((column) => (
                <ColumnReviewColumnCard
                  key={`${column.position}-${column.original_name}`}
                  column={column}
                  onChange={(patch) =>
                    review.updateColumn(column.position, patch)
                  }
                />
              ))}
            </ul>
          </>
        )}
      </div>

      <SheetFooter className="shrink-0 border-t sm:flex-row sm:justify-between">
        <p className="min-w-0 text-xs text-muted-foreground">
          Analysis uses non-ignored columns and your empty-cell policies.
          {review.save.isPending
            ? " Saving…"
            : review.lastSaved
              ? " Saved."
              : null}
        </p>
        <div className="flex shrink-0 gap-2">
          <Button type="button" variant="outline" onClick={review.handleCancel}>
            Cancel
          </Button>
          <Button
            type="button"
            disabled={!review.canDone || review.isPreparing}
            onClick={review.handleDone}
          >
            {review.save.isPending ? (
              <LoaderCircleIcon className="animate-spin" />
            ) : null}
            Done
          </Button>
        </div>
      </SheetFooter>
    </SheetContent>
  )
}
