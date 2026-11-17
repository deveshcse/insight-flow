"use client"

import {
  applyStatusOverrides,
  type RowStatus,
} from "@/features/documents/lib/row-ranges"
import type { Document, DocumentProfile } from "@/features/documents/types"
import type { useSaveFileProfile } from "@/features/documents/hooks/use-documents"

type MetaLike = {
  data_handling?: string | null
} | null

export function saveDocumentDataReviewSelection(args: {
  documentId: string
  profile: DocumentProfile | null
  fileTotal: number
  overrides: Record<number, RowStatus>
  meta: MetaLike
  saveProfile: ReturnType<typeof useSaveFileProfile>
  onSuccess: (saved: Document) => void
  clearOverrides: () => void
}) {
  const fp = args.profile?.file_profile
  const next = applyStatusOverrides(
    args.fileTotal,
    fp?.usable_row_ranges || [],
    fp?.ignored_row_ranges || [],
    args.overrides
  )
  args.saveProfile.mutate(
    {
      documentId: args.documentId,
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
          args.meta?.data_handling ||
          args.profile?.file_profile?.data_handling ||
          undefined,
      },
    },
    {
      onSuccess: (saved) => {
        args.clearOverrides()
        args.onSuccess(saved)
      },
    }
  )
}
