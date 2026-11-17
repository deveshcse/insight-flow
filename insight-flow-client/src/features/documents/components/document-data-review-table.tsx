"use client"

import { LoaderCircleIcon } from "lucide-react"

import { Button } from "@/components/ui/button"
import { DocumentDataReviewGrid } from "@/features/documents/components/document-data-review-grid"
import { DocumentDataReviewToolbar } from "@/features/documents/components/document-data-review-toolbar"
import type { DocumentDataReviewTableProps } from "@/features/documents/components/document-data-review-types"
import { useDocumentDataReview } from "@/features/documents/hooks/use-document-data-review"

export type { DocumentDataReviewTableProps }

export function DocumentDataReviewTable({
  document,
  profile,
  onProfileSaved,
}: DocumentDataReviewTableProps) {
  const review = useDocumentDataReview(document, profile, onProfileSaved)

  if (review.rowsQuery.isLoading || review.filterMismatch) {
    return (
      <div className="flex h-64 flex-col items-center justify-center gap-2 text-sm text-muted-foreground">
        <LoaderCircleIcon className="size-6 animate-spin" />
        Loading rows…
      </div>
    )
  }

  if (review.rowsQuery.isError || !review.meta) {
    return (
      <div className="flex h-64 flex-col items-center justify-center gap-3 text-sm">
        <p className="text-destructive">Could not load rows.</p>
        <Button
          type="button"
          variant="outline"
          onClick={() => void review.rowsQuery.refetch()}
        >
          Try again
        </Button>
      </div>
    )
  }

  return (
    <div className="flex min-h-0 flex-1 flex-col">
      <DocumentDataReviewToolbar
        meta={review.meta}
        fileTotal={review.fileTotal}
        statusFilter={review.statusFilter}
        pageInput={review.pageInput}
        totalPages={review.totalPages}
        loadedOffset={review.loadedOffset}
        dataCount={review.data.length}
        total={review.total}
        loadingDirection={review.loadingDirection}
        isFetching={review.rowsQuery.isFetching}
        dirty={review.dirty}
        savePending={review.saveProfile.isPending}
        onStatusFilter={review.changeStatusFilter}
        onPageInput={review.setPageInput}
        onPageFocus={review.setPageFocused}
        onJump={review.jumpToPage}
        onSave={review.handleSave}
      />
      {review.meta.data_handling ? (
        <p className="shrink-0 border-b px-4 py-2 text-xs text-muted-foreground wrap-break-words">
          {review.meta.data_handling}
        </p>
      ) : null}
      <DocumentDataReviewGrid
        scrollRef={review.scrollRef}
        meta={review.meta}
        statusFilter={review.statusFilter}
        dataCount={review.data.length}
        isFetching={review.rowsQuery.isFetching}
        isFetchingNextPage={review.rowsQuery.isFetchingNextPage}
        hasNextPage={Boolean(review.rowsQuery.hasNextPage)}
        table={review.table}
        tableRows={review.tableRows}
        virtualizer={review.virtualizer}
        virtualItems={review.virtualItems}
      />
    </div>
  )
}
