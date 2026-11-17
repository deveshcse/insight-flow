"use client"

import { useEffect, useLayoutEffect, useMemo, useRef, useState } from "react"
import {
  createColumnHelper,
  tableFeatures,
  useTable,
} from "@tanstack/react-table"
import { useVirtualizer } from "@tanstack/react-virtual"
import { LoaderCircleIcon } from "lucide-react"

import { Button } from "@/components/ui/button"
import { Checkbox } from "@/components/ui/checkbox"
import { Input } from "@/components/ui/input"
import {
  useInfiniteDocumentRows,
  useSaveFileProfile,
} from "@/features/documents/hooks/use-documents"
import {
  applyStatusOverrides,
  type RowStatus,
} from "@/features/documents/lib/row-ranges"
import type {
  Document,
  DocumentProfile,
  DocumentRow,
  DocumentRowStatusFilter,
} from "@/features/documents/types"
import { cn } from "@/lib/utils"

type DocumentDataReviewTableProps = {
  document: Document
  profile: DocumentProfile | null
  onProfileSaved: (document: Document) => void
}

type RowView = DocumentRow & { effective: RowStatus }

const features = tableFeatures({})
const helper = createColumnHelper<typeof features, RowView>()
const PAGE = 100
const ROW_HEIGHT = 34

export function DocumentDataReviewTable({
  document,
  profile,
  onProfileSaved,
}: DocumentDataReviewTableProps) {
  const [overrides, setOverrides] = useState<Record<number, RowStatus>>({})
  const [startOffset, setStartOffset] = useState(0)
  const [pageInput, setPageInput] = useState("1")
  const [pageFocused, setPageFocused] = useState(false)
  const [statusFilter, setStatusFilter] =
    useState<DocumentRowStatusFilter>("all")
  const rowsQuery = useInfiniteDocumentRows(
    document.id,
    PAGE,
    true,
    startOffset,
    statusFilter
  )
  const saveProfile = useSaveFileProfile()
  const scrollRef = useRef<HTMLDivElement>(null)
  const pendingScrollAdjust = useRef<{
    height: number
    top: number
    loadedOffset: number
  } | null>(null)

  const pages = rowsQuery.data?.pages
  const meta = pages?.[0]
  const loadedOffset = pages?.[0]?.offset ?? startOffset
  const flatRows = useMemo(
    () => pages?.flatMap((page) => page.rows) ?? [],
    [pages]
  )
  const totalPages = Math.max(1, Math.ceil((meta?.total_rows ?? 0) / PAGE) || 1)

  const data = useMemo<RowView[]>(() => {
    const mapped = flatRows.map((row) => {
      const apiStatus: RowStatus =
        row.status === "ignore" ? "ignore" : "keep"
      return {
        ...row,
        status: apiStatus,
        effective: overrides[row.row_index] ?? apiStatus,
      }
    })
    // Client-side safety net: honor the active filter even if a page was
    // cached under the wrong key, and hide rows flipped by local overrides.
    if (statusFilter === "all") return mapped
    return mapped.filter((row) => row.effective === statusFilter)
  }, [flatRows, overrides, statusFilter])

  const columns = useMemo(() => {
    const cols = meta?.columns || []
    return helper.columns([
      helper.display({
        id: "keep",
        header: "Keep",
        cell: ({ row }) => {
          const item = row.original
          const kept = item.effective === "keep"
          return (
            <Checkbox
              key={`${item.row_index}-${item.effective}`}
              checked={kept}
              onCheckedChange={(checked) => {
                setOverrides((prev) => ({
                  ...prev,
                  [item.row_index]: checked === true ? "keep" : "ignore",
                }))
              }}
              aria-label={
                kept
                  ? `Keep row ${item.row_index}`
                  : `Ignored row ${item.row_index} (unchecked = ignore)`
              }
            />
          )
        },
      }),
      helper.accessor("row_index", {
        header: "#",
        cell: ({ getValue }) => (
          <span className="font-mono text-xs text-muted-foreground">
            {getValue()}
          </span>
        ),
      }),
      ...cols.map((name) =>
        helper.accessor((row) => row.values[name], {
          id: name,
          header: name,
          cell: ({ getValue }) => {
            const value = getValue()
            const text = value == null || value === "" ? "—" : String(value)
            return (
              <span className="block max-w-[10rem] truncate" title={text}>
                {text}
              </span>
            )
          },
        })
      ),
    ])
    // Rebuild when row statuses change — Table v9 cell renders can otherwise keep a stale checked state.
  }, [meta?.columns, data, statusFilter])

  const table = useTable({
    features,
    columns,
    data,
    // Stable ids so virtualized recycled cells don't keep a prior row's checked state.
    getRowId: (row) => String(row.row_index),
  })

  const tableRows = table.getRowModel().rows
  const virtualizer = useVirtualizer({
    count: tableRows.length,
    getScrollElement: () => scrollRef.current,
    estimateSize: () => ROW_HEIGHT,
    overscan: 16,
  })

  const virtualItems = virtualizer.getVirtualItems()
  const paddingTop = virtualItems[0]?.start ?? 0
  const paddingBottom =
    virtualizer.getTotalSize() -
    (virtualItems[virtualItems.length - 1]?.end ?? 0)

  useEffect(() => {
    const last = virtualItems[virtualItems.length - 1]
    if (!last) return
    if (
      last.index >= tableRows.length - 15 &&
      rowsQuery.hasNextPage &&
      !rowsQuery.isFetchingNextPage
    ) {
      void rowsQuery.fetchNextPage()
    }
  }, [
    virtualItems,
    tableRows.length,
    rowsQuery.hasNextPage,
    rowsQuery.isFetchingNextPage,
    rowsQuery.fetchNextPage,
  ])

  useEffect(() => {
    const first = virtualItems[0]
    if (!first) return
    if (
      first.index > 15 ||
      !rowsQuery.hasPreviousPage ||
      rowsQuery.isFetchingPreviousPage
    ) {
      return
    }
    const el = scrollRef.current
    if (el) {
      pendingScrollAdjust.current = {
        height: el.scrollHeight,
        top: el.scrollTop,
        loadedOffset,
      }
    }
    void rowsQuery.fetchPreviousPage()
  }, [
    virtualItems,
    loadedOffset,
    rowsQuery.hasPreviousPage,
    rowsQuery.isFetchingPreviousPage,
    rowsQuery.fetchPreviousPage,
  ])

  // Keep the viewport anchored when earlier rows are prepended.
  useLayoutEffect(() => {
    const el = scrollRef.current
    const pending = pendingScrollAdjust.current
    if (!el || !pending) return
    // Ignore stale pending from a failed upward fetch once later pages grow.
    if (loadedOffset >= pending.loadedOffset) {
      pendingScrollAdjust.current = null
      return
    }
    const delta = el.scrollHeight - pending.height
    if (delta > 0) {
      el.scrollTop = pending.top + delta
    }
    pendingScrollAdjust.current = null
  }, [flatRows.length, loadedOffset])

  // Keep the page input in sync with the first visible row (unless editing).
  useEffect(() => {
    if (pageFocused) return
    const first = virtualItems[0]
    if (!first) return
    if (statusFilter === "all") {
      const row = tableRows[first.index]?.original
      if (!row) return
      setPageInput(String(Math.floor(row.row_index / PAGE) + 1))
      return
    }
    // Filtered pages are over the matched list, not absolute file row indexes.
    setPageInput(String(Math.floor((loadedOffset + first.index) / PAGE) + 1))
  }, [virtualItems, tableRows, pageFocused, statusFilter, loadedOffset])

  useEffect(() => {
    pendingScrollAdjust.current = null
    scrollRef.current?.scrollTo({ top: 0 })
  }, [startOffset, statusFilter])

  const dirty = Object.keys(overrides).length > 0
  const total = meta?.total_rows ?? 0
  const fileTotal =
    meta?.file_row_count ??
    profile?.row_count ??
    (meta ? meta.kept + meta.ignored : total)
  const colCount = Math.max(2, (meta?.columns.length || 0) + 2)
  const loadingDirection = rowsQuery.isFetchingPreviousPage
    ? "earlier"
    : rowsQuery.isFetchingNextPage
      ? "later"
      : null

  function jumpToPage(raw: string) {
    const parsed = Number.parseInt(raw, 10)
    if (!Number.isFinite(parsed)) return
    const page = Math.min(totalPages, Math.max(1, parsed))
    setPageInput(String(page))
    setStartOffset((page - 1) * PAGE)
  }

  function changeStatusFilter(next: DocumentRowStatusFilter) {
    if (next === statusFilter) return
    setOverrides({})
    setStatusFilter(next)
    setStartOffset(0)
    setPageInput("1")
  }

  function handleSave() {
    const fp = profile?.file_profile
    const usable = fp?.usable_row_ranges || []
    const ignored = fp?.ignored_row_ranges || []
    const next = applyStatusOverrides(fileTotal, usable, ignored, overrides)
    saveProfile.mutate(
      {
        documentId: document.id,
        payload: {
          usable_row_ranges: next.usable,
          ignored_row_ranges: next.ignored,
          analysis_status: next.usable.length
            ? next.ignored.length
              ? "partial"
              : "ready"
            : "blocked",
          needs_user_confirm: false,
          data_handling:
            meta?.data_handling ||
            profile?.file_profile?.data_handling ||
            undefined,
        },
      },
      {
        onSuccess: (saved) => {
          setOverrides({})
          onProfileSaved(saved)
        },
      }
    )
  }

  const filterMismatch =
    Boolean(meta?.status_filter) && meta?.status_filter !== statusFilter

  if (rowsQuery.isLoading || filterMismatch) {
    return (
      <div className="flex h-64 flex-col items-center justify-center gap-2 text-sm text-muted-foreground">
        <LoaderCircleIcon className="size-6 animate-spin" />
        Loading rows…
      </div>
    )
  }

  if (rowsQuery.isError || !meta) {
    return (
      <div className="flex h-64 flex-col items-center justify-center gap-3 text-sm">
        <p className="text-destructive">Could not load rows.</p>
        <Button
          type="button"
          variant="outline"
          onClick={() => void rowsQuery.refetch()}
        >
          Try again
        </Button>
      </div>
    )
  }

  return (
    <div className="flex min-h-0 flex-1 flex-col">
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
                onClick={() => changeStatusFilter(value)}
              >
                {label}
                {value === "ignore" ? ` (${meta.ignored.toLocaleString()})` : ""}
                {value === "keep" ? ` (${meta.kept.toLocaleString()})` : ""}
              </Button>
            ))}
          </div>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <form
            className="flex items-center gap-1.5"
            onSubmit={(event) => {
              event.preventDefault()
              jumpToPage(pageInput)
            }}
          >
            <label htmlFor="data-review-page" className="whitespace-nowrap">
              Page
            </label>
            <Input
              id="data-review-page"
              type="number"
              min={1}
              max={totalPages}
              inputMode="numeric"
              value={pageInput}
              onChange={(event) => setPageInput(event.target.value)}
              onFocus={() => setPageFocused(true)}
              onBlur={() => {
                setPageFocused(false)
                jumpToPage(pageInput)
              }}
              className="h-8 w-16 px-2 text-center tabular-nums"
              aria-label="Go to page"
            />
            <span className="tabular-nums whitespace-nowrap">
              / {totalPages.toLocaleString()}
            </span>
            <Button
              type="submit"
              variant="outline"
              size="sm"
              disabled={rowsQuery.isFetching}
            >
              Go
            </Button>
          </form>
          <span className="tabular-nums">
            {statusFilter === "all"
              ? `from row ${(loadedOffset + 1).toLocaleString()}`
              : `showing ${data.length.toLocaleString()} of ${total.toLocaleString()} ${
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
                  onClick={() => jumpToPage("1")}
                >
                  Start
                </button>
              </>
            ) : null}
          </span>
          <Button
            type="button"
            size="sm"
            disabled={!dirty || saveProfile.isPending}
            onClick={handleSave}
          >
            {saveProfile.isPending ? (
              <LoaderCircleIcon className="animate-spin" />
            ) : null}
            Save row selection
          </Button>
        </div>
      </div>

      {meta.data_handling ? (
        <p className="shrink-0 border-b px-4 py-2 text-xs text-muted-foreground wrap-break-words">
          {meta.data_handling}
        </p>
      ) : null}

      <div ref={scrollRef} className="min-h-0 flex-1 overflow-auto">
        {data.length === 0 && !rowsQuery.isFetching ? (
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
        {rowsQuery.isFetchingNextPage ? (
          <div className="flex items-center justify-center gap-2 py-3 text-xs text-muted-foreground">
            <LoaderCircleIcon className="size-4 animate-spin" />
            Loading more rows…
          </div>
        ) : null}
        {!rowsQuery.hasNextPage && data.length > 0 ? (
          <p className="py-3 text-center text-xs text-muted-foreground">
            {statusFilter === "all" ? "End of file" : "End of filtered rows"}
          </p>
        ) : null}
      </div>
    </div>
  )
}
