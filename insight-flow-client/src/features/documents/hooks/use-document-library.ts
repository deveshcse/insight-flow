"use client"

import { useShareSession } from "@/features/analysis/share-session"
import {
  useDeleteDocument,
  useDocuments,
  useUploadDocument,
} from "@/features/documents/hooks/use-documents"
import {
  useShareDocuments,
  useUploadShareDocument,
} from "@/features/documents/hooks/use-share-documents"
import type { Document } from "@/features/documents/types"

type DocumentLibrary = {
  documents: Document[]
  isLoading: boolean
  isError: boolean
  canDelete: boolean
  upload: ReturnType<typeof useUploadDocument>
  remove: ReturnType<typeof useDeleteDocument> | null
}

/** Owned library on /app; conversation-attached library on /share. */
export function useDocumentLibrary(open: boolean): DocumentLibrary {
  const share = useShareSession()
  const shareToken = share?.shareToken ?? null
  const isShare = Boolean(shareToken)

  const owned = useDocuments(open && !isShare, {
    refetchWhileIndexing: true,
  })
  const shared = useShareDocuments(shareToken, open && isShare, {
    refetchWhileIndexing: true,
  })
  const uploadOwned = useUploadDocument()
  const uploadShared = useUploadShareDocument(shareToken)
  const removeOwned = useDeleteDocument()

  if (isShare) {
    return {
      documents: shared.data ?? [],
      isLoading: shared.isLoading,
      isError: shared.isError,
      canDelete: false,
      upload: uploadShared,
      remove: null,
    }
  }

  return {
    documents: owned.data ?? [],
    isLoading: owned.isLoading,
    isError: owned.isError,
    canDelete: true,
    upload: uploadOwned,
    remove: removeOwned,
  }
}
