import type { RowStatus } from "@/features/documents/lib/row-ranges"
import type {
  Document,
  DocumentProfile,
  DocumentRow,
} from "@/features/documents/types"

export const DATA_REVIEW_PAGE = 100
export const DATA_REVIEW_ROW_HEIGHT = 34

export type DocumentDataReviewTableProps = {
  document: Document
  profile: DocumentProfile | null
  onProfileSaved: (document: Document) => void
}

export type RowView = DocumentRow & { effective: RowStatus }
