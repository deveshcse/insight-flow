"use client"

import { useMemo, useRef, useState } from "react"
import { useVirtualizer } from "@tanstack/react-virtual"
import { useTable } from "@tanstack/react-table"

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
  DocumentRowStatusFilter,
} from "@/features/documents/types"

import {
  buildDataReviewColumns,
  features,
} from "../components/document-data-review-columns"
import {
  DATA_REVIEW_PAGE,
  DATA_REVIEW_ROW_HEIGHT,
  type RowView,
} from "../components/document-data-review-types"
import { useDocumentDataReviewScroll } from "./use-document-data-review-scroll"

export function useDocumentDataReview(
  document: Document,
  profile: DocumentProfile | null,
  onProfileSaved: (document: Document) => void
) {
  const [overrides, setOverrides] = useState<Record<number, RowStatus>>({})
  const [startOffset, setStartOffset] = useState(0)
  const [pageInput, setPageInput] = useState("1")
  const [pageFocused, setPageFocused] = useState(false)
  const [statusFilter, setStatusFilter] =
    useState<DocumentRowStatusFilter>("all")
  const rowsQuery = useInfiniteDocumentRows(
    document.id,
    DATA_REVIEW_PAGE,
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
  const totalPages = Math.max(
    1,
    Math.ceil((meta?.total_rows ?? 0) / DATA_REVIEW_PAGE) || 1
  )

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
    if (statusFilter === "all") return mapped
    return mapped.filter((row) => row.effective === statusFilter)
  }, [flatRows, overrides, statusFilter])

  const columns = useMemo(
    () =>
      buildDataReviewColumns(meta?.columns || [], (rowIndex, status) => {
        setOverrides((prev) => ({ ...prev, [rowIndex]: status }))
      }),
    // Rebuild when row statuses change — Table v9 can keep a stale checked state.
    [meta?.columns, data, statusFilter]
  )

  const table = useTable({
    features,
    columns,
    data,
    getRowId: (row) => String(row.row_index),
  })
  const tableRows = table.getRowModel().rows
  const virtualizer = useVirtualizer({
    count: tableRows.length,
    getScrollElement: () => scrollRef.current,
    estimateSize: () => DATA_REVIEW_ROW_HEIGHT,
    overscan: 16,
  })
  const virtualItems = virtualizer.getVirtualItems()

  useDocumentDataReviewScroll({
    scrollRef,
    pendingScrollAdjust,
    virtualItems,
    tableRowsLength: tableRows.length,
    flatRowsLength: flatRows.length,
    loadedOffset,
    startOffset,
    statusFilter,
    pageFocused,
    tableRows,
    setPageInput,
    rowsQuery,
  })

  const dirty = Object.keys(overrides).length > 0
  const total = meta?.total_rows ?? 0
  const fileTotal =
    meta?.file_row_count ??
    profile?.row_count ??
    (meta ? meta.kept + meta.ignored : total)

  function jumpToPage(raw: string) {
    const parsed = Number.parseInt(raw, 10)
    if (!Number.isFinite(parsed)) return
    const page = Math.min(totalPages, Math.max(1, parsed))
    setPageInput(String(page))
    setStartOffset((page - 1) * DATA_REVIEW_PAGE)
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
    const next = applyStatusOverrides(
      fileTotal,
      fp?.usable_row_ranges || [],
      fp?.ignored_row_ranges || [],
      overrides
    )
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

  return {
    scrollRef,
    rowsQuery,
    meta,
    data,
    table,
    tableRows,
    virtualizer,
    virtualItems,
    statusFilter,
    pageInput,
    setPageInput,
    setPageFocused,
    totalPages,
    loadedOffset,
    total,
    fileTotal,
    dirty,
    filterMismatch:
      Boolean(meta?.status_filter) && meta?.status_filter !== statusFilter,
    saveProfile,
    jumpToPage,
    changeStatusFilter,
    handleSave,
    loadingDirection: rowsQuery.isFetchingPreviousPage
      ? ("earlier" as const)
      : rowsQuery.isFetchingNextPage
        ? ("later" as const)
        : null,
  }
}
