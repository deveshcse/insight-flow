"use client"

import { useState } from "react"
import { isAxiosError } from "axios"
import { toast } from "sonner"

import { analysisKeys } from "@/features/analysis/api/query-keys"
import {
  listShareDocuments,
  prepareShareColumns,
  saveShareColumns,
  uploadShareDocument,
} from "@/features/documents/api/share-documents"
import { documentKeys } from "@/features/documents/api/query-keys"
import type {
  Document,
  PrepareColumnsResponse,
  SaveColumnsRequest,
} from "@/features/documents/types"
import { useAppMutation } from "@/hooks/use-app-mutation"
import { useAppQuery } from "@/hooks/use-app-query"

function apiErrorMessage(error: unknown, fallback: string) {
  if (!isAxiosError(error)) return fallback
  const detail = error.response?.data?.detail
  if (typeof detail === "string" && detail.trim()) return detail
  return fallback
}

export function useShareDocuments(
  token: string | null,
  enabled = true,
  options?: { refetchWhileIndexing?: boolean }
) {
  return useAppQuery(() => ({
    queryKey: documentKeys.shareList(token || "none"),
    queryFn: () => listShareDocuments(token!),
    enabled: Boolean(token) && enabled,
    staleTime: 15_000,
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

export function useUploadShareDocument(token: string | null) {
  const [progress, setProgress] = useState(0)

  const mutation = useAppMutation<Document, Error, File>(({ queryClient }) => ({
    mutationKey: [...documentKeys.all, "share-upload", token || "none"],
    mutationFn: (file) => {
      if (!token) throw new Error("Missing share token")
      return uploadShareDocument(token, file, { onProgress: setProgress })
    },
    onMutate: () => {
      setProgress(0)
    },
    onSuccess: (document) => {
      setProgress(100)
      if (!token) return
      queryClient.setQueryData<Document[]>(
        documentKeys.shareList(token),
        (existing = []) => [
          document,
          ...existing.filter((item) => item.id !== document.id),
        ]
      )
      queryClient.setQueryData(
        documentKeys.shareDetail(token, document.id),
        document
      )
      void queryClient.invalidateQueries({
        queryKey: analysisKeys.sharedConversation(token),
      })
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

export function usePrepareShareColumns(token: string | null) {
  return useAppMutation<PrepareColumnsResponse, Error, string>(() => ({
    mutationKey: [...documentKeys.all, "share-prepare", token || "none"],
    mutationFn: (documentId) => {
      if (!token) throw new Error("Missing share token")
      return prepareShareColumns(token, documentId)
    },
    onError: (error) => {
      toast.error(apiErrorMessage(error, "Could not prepare columns"))
    },
  }))
}

export function useSaveShareColumns(token: string | null) {
  return useAppMutation<
    Document,
    Error,
    { documentId: string; payload: SaveColumnsRequest; silent?: boolean }
  >(({ queryClient }) => ({
    mutationKey: [...documentKeys.all, "share-save-columns", token || "none"],
    mutationFn: ({ documentId, payload }) => {
      if (!token) throw new Error("Missing share token")
      return saveShareColumns(token, documentId, payload)
    },
    onSuccess: (document, variables) => {
      if (!token) return
      void queryClient.invalidateQueries({
        queryKey: documentKeys.shareList(token),
      })
      queryClient.setQueryData(
        documentKeys.shareDetail(token, document.id),
        document
      )
      void queryClient.invalidateQueries({
        queryKey: analysisKeys.sharedConversation(token),
      })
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
