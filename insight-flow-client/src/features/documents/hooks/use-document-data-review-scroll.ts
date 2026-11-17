"use client"

import {
  useEffect,
  useLayoutEffect,
  type RefObject,
} from "react"

import type { DocumentRowStatusFilter } from "@/features/documents/types"
import type { useInfiniteDocumentRows } from "@/features/documents/hooks/use-documents"

import {
  DATA_REVIEW_PAGE,
  type RowView,
} from "../components/document-data-review-types"

type PendingScroll = {
  height: number
  top: number
  loadedOffset: number
}

type Args = {
  scrollRef: RefObject<HTMLDivElement | null>
  pendingScrollAdjust: RefObject<PendingScroll | null>
  virtualItems: { index: number; start: number; end: number }[]
  tableRowsLength: number
  flatRowsLength: number
  loadedOffset: number
  startOffset: number
  statusFilter: DocumentRowStatusFilter
  pageFocused: boolean
  tableRows: { original: RowView }[]
  setPageInput: (value: string) => void
  rowsQuery: ReturnType<typeof useInfiniteDocumentRows>
}

export function useDocumentDataReviewScroll({
  scrollRef,
  pendingScrollAdjust,
  virtualItems,
  tableRowsLength,
  flatRowsLength,
  loadedOffset,
  startOffset,
  statusFilter,
  pageFocused,
  tableRows,
  setPageInput,
  rowsQuery,
}: Args) {
  useEffect(() => {
    const last = virtualItems[virtualItems.length - 1]
    if (!last) return
    if (
      last.index >= tableRowsLength - 15 &&
      rowsQuery.hasNextPage &&
      !rowsQuery.isFetchingNextPage
    ) {
      void rowsQuery.fetchNextPage()
    }
  }, [
    virtualItems,
    tableRowsLength,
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
    scrollRef,
    pendingScrollAdjust,
  ])

  useLayoutEffect(() => {
    const el = scrollRef.current
    const pending = pendingScrollAdjust.current
    if (!el || !pending) return
    if (loadedOffset >= pending.loadedOffset) {
      pendingScrollAdjust.current = null
      return
    }
    const delta = el.scrollHeight - pending.height
    if (delta > 0) el.scrollTop = pending.top + delta
    pendingScrollAdjust.current = null
  }, [flatRowsLength, loadedOffset, scrollRef, pendingScrollAdjust])

  useEffect(() => {
    if (pageFocused) return
    const first = virtualItems[0]
    if (!first) return
    if (statusFilter === "all") {
      const row = tableRows[first.index]?.original
      if (!row) return
      setPageInput(String(Math.floor(row.row_index / DATA_REVIEW_PAGE) + 1))
      return
    }
    setPageInput(
      String(Math.floor((loadedOffset + first.index) / DATA_REVIEW_PAGE) + 1)
    )
  }, [
    virtualItems,
    tableRows,
    pageFocused,
    statusFilter,
    loadedOffset,
    setPageInput,
  ])

  useEffect(() => {
    pendingScrollAdjust.current = null
    scrollRef.current?.scrollTo({ top: 0 })
  }, [startOffset, statusFilter, scrollRef, pendingScrollAdjust])
}
