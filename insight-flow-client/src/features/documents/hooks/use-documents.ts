"use client"

import { toast } from "sonner"

import {
  deleteDocument,
  listDocuments,
  uploadDocument,
} from "@/features/documents/api/documents"
import { documentKeys } from "@/features/documents/api/query-keys"
import type { Document } from "@/features/documents/types"
import { useAppMutation } from "@/hooks/use-app-mutation"
import { useAppQuery } from "@/hooks/use-app-query"

export function useDocuments(enabled = true) {
  return useAppQuery(() => ({
    queryKey: documentKeys.list(),
    queryFn: listDocuments,
    enabled,
  }))
}

export function useUploadDocument() {
  return useAppMutation<Document, Error, File>(({ queryClient }) => ({
    mutationKey: [...documentKeys.all, "upload"],
    mutationFn: uploadDocument,
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: documentKeys.list() })
      toast.success("Document uploaded")
    },
    onError: () => {
      toast.error("Could not upload document")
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
