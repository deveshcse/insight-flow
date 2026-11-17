"use client"

import { useState } from "react"
import {
  useInfiniteQuery,
  type InfiniteData,
} from "@tanstack/react-query"
import { isAxiosError } from "axios"
import { toast } from "sonner"

import {
  deleteDocument,
  getDocument,
  listDocumentRows,
  listDocuments,
  prepareColumns,
  saveColumns,
  saveFileProfile,
  uploadDocument,
} from "@/features/documents/api/documents"
import { analysisKeys } from "@/features/analysis/api/query-keys"
import { documentKeys } from "@/features/documents/api/query-keys"
import type {
  Document,
  DocumentRowsResponse,
  PrepareColumnsResponse,
  SaveColumnsRequest,
  SaveFileProfileRequest,
} from "@/features/documents/types"
import { useAppMutation } from "@/hooks/use-app-mutation"
import { useAppQuery } from "@/hooks/use-app-query"

function apiErrorMessage(error: unknown, fallback: string) {
  if (!isAxiosError(error)) return fallback
  const detail = error.response?.data?.detail
  if (typeof detail === "string" && detail.trim()) return detail
  return fallback
}

export function useDocuments(enabled = true) {
  return useAppQuery(() => ({
    queryKey: documentKeys.list(),
    queryFn: listDocuments,
    enabled,
    staleTime: 60_000,
  }))
}

export function useDocument(documentId: string | null | undefined) {
  return useAppQuery(() => ({
    queryKey: documentKeys.detail(documentId || "none"),
    queryFn: () => getDocument(documentId!),
    enabled: Boolean(documentId),
    staleTime: 60_000,
  }))
}

export function useUploadDocument() {
  const [progress, setProgress] = useState(0)

  const mutation = useAppMutation<Document, Error, File>(({ queryClient }) => ({
    mutationKey: [...documentKeys.all, "upload"],
    mutationFn: (file) =>
      uploadDocument(file, {
        onProgress: setProgress,
      }),
    onMutate: () => {
      setProgress(0)
    },
    onSuccess: () => {
      setProgress(100)
      void queryClient.invalidateQueries({ queryKey: documentKeys.list() })
      toast.success("Document uploaded — select it to review columns")
    },
    onError: (error) => {
      toast.error(apiErrorMessage(error, "Could not upload document"))
    },
    onSettled: () => {
      setProgress(0)
    },
  }))

  return { ...mutation, progress }
}

export function usePrepareColumns() {
  return useAppMutation<PrepareColumnsResponse, Error, string>(() => ({
    mutationKey: [...documentKeys.all, "prepare-columns"],
    mutationFn: prepareColumns,
    onError: (error) => {
      toast.error(apiErrorMessage(error, "Could not prepare columns"))
    },
  }))
}

export function useSaveColumns() {
  return useAppMutation<
    Document,
    Error,
    { documentId: string; payload: SaveColumnsRequest; silent?: boolean }
  >(({ queryClient }) => ({
    mutationKey: [...documentKeys.all, "save-columns"],
    mutationFn: ({ documentId, payload }) => saveColumns(documentId, payload),
    onSuccess: (document, variables) => {
      void queryClient.invalidateQueries({ queryKey: documentKeys.list() })
      void queryClient.invalidateQueries({
        queryKey: analysisKeys.suggestions(document.id),
      })
      // Row keep/ignore comes from profile.file_profile — refresh Data tab.
      void queryClient.invalidateQueries({
        queryKey: [...documentKeys.all, "rows", document.id],
      })
      queryClient.setQueryData(documentKeys.detail(document.id), document)
      if (variables.silent) return
      const used = document.columns.filter((c) => !c.is_ignored).length
      const ignored = document.columns.filter((c) => c.is_ignored).length
      toast.success(
        `Columns saved · ${used} used${ignored ? ` · ${ignored} ignored` : ""}`
      )
    },
    onError: (error) => {
      toast.error(apiErrorMessage(error, "Could not save columns"))
    },
  }))
}

export function useDeleteDocument() {
  return useAppMutation<void, Error, string>(({ queryClient }) => ({
    mutationKey: [...documentKeys.all, "delete"],
    mutationFn: deleteDocument,
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: documentKeys.list() })
      toast.success("Document deleted")
    },
    onError: () => {
      toast.error("Could not delete document")
    },
  }))
}

const DEFAULT_ROW_PAGE = 100

export function useInfiniteDocumentRows(
  documentId: string | null | undefined,
  limit = DEFAULT_ROW_PAGE,
  enabled = true,
  startOffset = 0,
  status: "all" | "keep" | "ignore" = "all"
) {
  const safeStart = Math.max(0, Math.floor(startOffset))
  const statusFilter = status || "all"
  return useInfiniteQuery<
    DocumentRowsResponse,
    Error,
    InfiniteData<DocumentRowsResponse>,
    ReturnType<typeof documentKeys.rowsInfinite>,
    number
  >({
    queryKey: documentKeys.rowsInfinite(
      documentId || "none",
      limit,
      safeStart,
      statusFilter
    ),
    queryFn: ({ pageParam }) =>
      listDocumentRows(documentId!, {
        offset: pageParam,
        limit,
        status: statusFilter,
      }),
    initialPageParam: safeStart,
    getNextPageParam: (last) => {
      if (!last.rows.length) return undefined
      const next = last.offset + last.rows.length
      return next < last.total_rows ? next : undefined
    },
    getPreviousPageParam: (first) => {
      if (first.offset <= 0) return undefined
      return Math.max(0, first.offset - limit)
    },
    enabled: Boolean(documentId) && enabled,
    staleTime: 30_000,
  })
}

export function useDocumentRows(
  documentId: string | null | undefined,
  offset: number,
  limit = DEFAULT_ROW_PAGE,
  enabled = true
) {
  return useAppQuery(() => ({
    queryKey: documentKeys.rows(documentId || "none", offset, limit),
    queryFn: () => listDocumentRows(documentId!, { offset, limit }),
    enabled: Boolean(documentId) && enabled,
    staleTime: 30_000,
  }))
}

export function useSaveFileProfile() {
  return useAppMutation<
    Document,
    Error,
    { documentId: string; payload: SaveFileProfileRequest }
  >(({ queryClient }) => ({
    mutationKey: [...documentKeys.all, "save-file-profile"],
    mutationFn: ({ documentId, payload }) =>
      saveFileProfile(documentId, payload),
    onSuccess: (document) => {
      void queryClient.invalidateQueries({ queryKey: documentKeys.list() })
      void queryClient.invalidateQueries({
        queryKey: [...documentKeys.all, "rows", document.id],
      })
      queryClient.setQueryData(documentKeys.detail(document.id), document)
      toast.success("Row selection saved")
    },
    onError: (error) => {
      toast.error(apiErrorMessage(error, "Could not save row selection"))
    },
  }))
}
