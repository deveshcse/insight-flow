"use client"

import type { RefObject } from "react"
import type { VirtualItem, Virtualizer } from "@tanstack/react-virtual"
import { LoaderCircleIcon } from "lucide-react"

import type { DocumentRowStatusFilter } from "@/features/documents/types"
import type { DocumentRowsResponse } from "@/features/documents/types"
import { cn } from "@/lib/utils"

import type { RowView } from "./document-data-review-types"

type TableLike = {
  getHeaderGroups: () => {
    id: string
    headers: {
      id: string
      isPlaceholder: boolean
    }[]
  }[]
  FlexRender: (props: { header?: unknown; cell?: unknown }) => React.ReactNode
}

type RowLike = {
  original: RowView
  getAllCells: () => { id: string }[]
}

type Props = {
  scrollRef: RefObject<HTMLDivElement | null>
  meta: DocumentRowsResponse
  statusFilter: DocumentRowStatusFilter
  dataCount: number
  isFetching: boolean
  isFetchingNextPage: boolean
  hasNextPage: boolean
  table: TableLike
  tableRows: RowLike[]
  virtualizer: Virtualizer<HTMLDivElement, Element>
  virtualItems: VirtualItem[]
}

export function DocumentDataReviewGrid({
  scrollRef,
  meta,
  statusFilter,
  dataCount,
  isFetching,
  isFetchingNextPage,
  hasNextPage,
  table,
  tableRows,
  virtualizer,
  virtualItems,
}: Props) {
  const colCount = Math.max(2, (meta.columns.length || 0) + 2)
  const paddingTop = virtualItems[0]?.start ?? 0
  const paddingBottom =
    virtualizer.getTotalSize() -
    (virtualItems[virtualItems.length - 1]?.end ?? 0)

  return (
    <div ref={scrollRef} className="min-h-0 flex-1 overflow-auto">
      {dataCount === 0 && !isFetching ? (
        <div className="flex h-48 flex-col items-center justify-center gap-1 px-4 text-sm text-muted-foreground">
          <p>
            {statusFilter === "ignore"
              ? meta.ignored === 0
                ? "No ignored rows in the current structure profile."
                : "No ignored rows in this view."
              : statusFilter === "keep"
                ? "No kept rows in this view."
                : "No rows to show."}
          </p>
          {statusFilter !== "all" ? (
            <p className="text-xs">
              Switch to All, or Re-run structure detection to refresh keep/ignore.
            </p>
          ) : null}
        </div>
      ) : (
        <table className="w-max min-w-full border-collapse text-left text-xs">
          <thead className="sticky top-0 z-10 bg-background">
            {table.getHeaderGroups().map((group) => (
              <tr key={group.id} className="border-b">
                {group.headers.map((header) => (
                  <th
                    key={header.id}
                    className="whitespace-nowrap px-2 py-2 font-medium text-muted-foreground"
                  >
                    {header.isPlaceholder ? null : (
                      <table.FlexRender header={header} />
                    )}
                  </th>
                ))}
              </tr>
            ))}
          </thead>
          <tbody>
            {paddingTop > 0 ? (
              <tr aria-hidden>
                <td
                  colSpan={colCount}
                  style={{ height: paddingTop, padding: 0, border: 0 }}
                />
              </tr>
            ) : null}
            {virtualItems.map((virtualRow) => {
              const row = tableRows[virtualRow.index]
              if (!row) return null
              const ignored = row.original.effective === "ignore"
              return (
                <tr
                  key={`${row.original.row_index}-${row.original.effective}`}
                  data-index={virtualRow.index}
                  data-status={row.original.effective}
                  ref={virtualizer.measureElement}
                  className={cn(
                    "border-b",
                    ignored
                      ? "bg-destructive/15 text-muted-foreground"
                      : "bg-background"
                  )}
                >
                  {row.getAllCells().map((cell) => (
                    <td
                      key={cell.id}
                      className={cn(
                        "px-2 py-1.5 align-middle",
                        ignored &&
                          "line-through decoration-destructive/50 opacity-80"
                      )}
                    >
                      <table.FlexRender cell={cell} />
                    </td>
                  ))}
                </tr>
              )
            })}
            {paddingBottom > 0 ? (
              <tr aria-hidden>
                <td
                  colSpan={colCount}
                  style={{ height: paddingBottom, padding: 0, border: 0 }}
                />
              </tr>
            ) : null}
          </tbody>
        </table>
      )}
      {isFetchingNextPage ? (
        <div className="flex items-center justify-center gap-2 py-3 text-xs text-muted-foreground">
          <LoaderCircleIcon className="size-4 animate-spin" />
          Loading more rows…
        </div>
      ) : null}
      {!hasNextPage && dataCount > 0 ? (
        <p className="py-3 text-center text-xs text-muted-foreground">
          {statusFilter === "all" ? "End of file" : "End of filtered rows"}
        </p>
      ) : null}
    </div>
  )
}
