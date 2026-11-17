"use client"

import { LoaderCircleIcon } from "lucide-react"

import { Button } from "@/components/ui/button"
import { DocumentDataReviewPageJump } from "@/features/documents/components/document-data-review-page-jump"
import type {
  DocumentRowStatusFilter,
  DocumentRowsResponse,
} from "@/features/documents/types"

type Props = {
  meta: DocumentRowsResponse
  fileTotal: number
  statusFilter: DocumentRowStatusFilter
  pageInput: string
  totalPages: number
  loadedOffset: number
  dataCount: number
  total: number
  loadingDirection: "earlier" | "later" | null
  isFetching: boolean
  dirty: boolean
  savePending: boolean
  onStatusFilter: (next: DocumentRowStatusFilter) => void
  onPageInput: (value: string) => void
  onPageFocus: (focused: boolean) => void
  onJump: (raw: string) => void
  onSave: () => void
}

export function DocumentDataReviewToolbar({
  meta,
  fileTotal,
  statusFilter,
  pageInput,
  totalPages,
  loadedOffset,
  dataCount,
  total,
  loadingDirection,
  isFetching,
  dirty,
  savePending,
  onStatusFilter,
  onPageInput,
  onPageFocus,
  onJump,
  onSave,
}: Props) {
  return (
    <div className="flex shrink-0 flex-wrap items-center justify-between gap-2 border-b px-4 py-2 text-xs text-muted-foreground">
      <div className="flex flex-wrap items-center gap-2">
        <span>
          {meta.kept.toLocaleString()} keep · {meta.ignored.toLocaleString()}{" "}
          ignore · {fileTotal.toLocaleString()} rows
          {meta.analysis_status ? ` · ${meta.analysis_status}` : ""}
        </span>
        <div
          className="flex items-center rounded-md border p-0.5"
          role="group"
          aria-label="Filter rows by status"
        >
          {(
            [
              ["all", "All"],
              ["keep", "Keep"],
              ["ignore", "Ignored"],
            ] as const
          ).map(([value, label]) => (
            <Button
              key={value}
              type="button"
              size="sm"
              variant={statusFilter === value ? "default" : "ghost"}
              className="h-7 px-2"
              onClick={() => onStatusFilter(value)}
            >
              {label}
              {value === "ignore"
                ? ` (${meta.ignored.toLocaleString()})`
                : ""}
              {value === "keep" ? ` (${meta.kept.toLocaleString()})` : ""}
            </Button>
          ))}
        </div>
      </div>
      <div className="flex flex-wrap items-center gap-2">
        <DocumentDataReviewPageJump
          pageInput={pageInput}
          totalPages={totalPages}
          isFetching={isFetching}
          onPageInput={onPageInput}
          onPageFocus={onPageFocus}
          onJump={onJump}
        />
        <span className="tabular-nums">
          {statusFilter === "all"
            ? `from row ${(loadedOffset + 1).toLocaleString()}`
            : `showing ${dataCount.toLocaleString()} of ${total.toLocaleString()} ${
                statusFilter === "ignore" ? "ignored" : "kept"
              }`}
          {loadingDirection === "earlier"
            ? " · loading earlier…"
            : loadingDirection === "later"
              ? " · loading…"
              : ""}
          {loadedOffset > 0 ? (
            <>
              {" · "}
              <button
                type="button"
                className="underline-offset-2 hover:underline"
                onClick={() => onJump("1")}
              >
                Start
              </button>
            </>
          ) : null}
        </span>
        <Button
          type="button"
          size="sm"
          disabled={!dirty || savePending}
          onClick={onSave}
        >
          {savePending ? <LoaderCircleIcon className="animate-spin" /> : null}
          Save row selection
        </Button>
      </div>
    </div>
  )
}
