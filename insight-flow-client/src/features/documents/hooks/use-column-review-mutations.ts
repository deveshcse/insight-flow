"use client"

import { useShareSession } from "@/features/analysis/share-session"
import {
  usePrepareColumns,
  useSaveColumns,
} from "@/features/documents/hooks/use-documents"
import {
  usePrepareShareColumns,
  useSaveShareColumns,
} from "@/features/documents/hooks/use-share-documents"

/** Owned column APIs on /app; share-token APIs under `/share`. */
export function useColumnReviewMutations() {
  const shareToken = useShareSession()?.shareToken ?? null
  const prepareOwned = usePrepareColumns()
  const saveOwned = useSaveColumns()
  const prepareShare = usePrepareShareColumns(shareToken)
  const saveShare = useSaveShareColumns(shareToken)

  if (shareToken) {
    return { prepare: prepareShare, save: saveShare }
  }
  return { prepare: prepareOwned, save: saveOwned }
}
