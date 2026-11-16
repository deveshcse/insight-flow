"use client"

import { useState } from "react"
import { isAxiosError } from "axios"
import { toast } from "sonner"

import {
  deleteDocument,
  getDocument,
  listDocuments,
  profileDocument,
  uploadDocument,
} from "@/features/documents/api/documents"
import { documentKeys } from "@/features/documents/api/query-keys"
import type { Document } from "@/features/documents/types"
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
    onSuccess: (document) => {
      setProgress(100)
      void queryClient.invalidateQueries({ queryKey: documentKeys.list() })
      if (document.profile) {
        toast.success(
          `Uploaded · ${document.profile.row_count} rows · ${document.profile.column_count} columns`
        )
      } else {
        toast.success("Document uploaded")
      }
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

export function useProfileDocument() {
  return useAppMutation<Document, Error, string>(({ queryClient }) => ({
    mutationKey: [...documentKeys.all, "profile"],
    mutationFn: profileDocument,
    onSuccess: (document) => {
      void queryClient.invalidateQueries({ queryKey: documentKeys.list() })
      queryClient.setQueryData(documentKeys.detail(document.id), document)
      toast.success(
        `Profile ready · ${document.profile?.row_count ?? 0} rows · ${document.profile?.column_count ?? 0} columns`
      )
    },
    onError: (error) => {
      toast.error(apiErrorMessage(error, "Could not profile document"))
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
