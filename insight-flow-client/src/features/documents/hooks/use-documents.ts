"use client"

import { useState } from "react"
import { isAxiosError } from "axios"
import { toast } from "sonner"

import {
  deleteDocument,
  getDocument,
  listDocuments,
  prepareColumns,
  saveColumns,
  uploadDocument,
} from "@/features/documents/api/documents"
import { analysisKeys } from "@/features/analysis/api/query-keys"
import { documentKeys } from "@/features/documents/api/query-keys"
import type {
  Document,
  PrepareColumnsResponse,
  SaveColumnsRequest,
} from "@/features/documents/types"
import { useAppMutation } from "@/hooks/use-app-mutation"
import { useAuthenticatedQuery } from "@/hooks/use-authenticated-query"

function apiErrorMessage(error: unknown, fallback: string) {
  if (!isAxiosError(error)) return fallback
  const detail = error.response?.data?.detail
  if (typeof detail === "string" && detail.trim()) return detail
  return fallback
}

export function useDocuments(
  enabled = true,
  options?: { refetchWhileIndexing?: boolean }
) {
  return useAuthenticatedQuery(() => ({
    queryKey: documentKeys.list(),
    queryFn: listDocuments,
    enabled,
    staleTime: 60_000,
    refetchInterval: (query) => {
      if (!options?.refetchWhileIndexing) return false
      const rows = query.state.data as Document[] | undefined
      const indexing = rows?.some(
        (doc) =>
          doc.file_type?.toLowerCase() === "pdf" &&
          doc.profile?.rag_status === "indexing"
      )
      return indexing ? 2500 : false
    },
  }))
}

export function useDocument(documentId: string | null | undefined) {
  return useAuthenticatedQuery(() => ({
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
    onSuccess: (document) => {
      setProgress(100)
      queryClient.setQueryData<Document[]>(
        documentKeys.list(),
        (existing = []) => [
          document,
          ...existing.filter((item) => item.id !== document.id),
        ]
      )
      queryClient.setQueryData(documentKeys.detail(document.id), document)
      void queryClient.invalidateQueries({ queryKey: documentKeys.list() })
      if (document.file_type?.toLowerCase() === "pdf") {
        toast.success("PDF uploaded — indexing for Q&A…")
        return
      }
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
