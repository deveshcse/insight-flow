import type { ConversationDetail } from "@/features/analysis/types"
import type { Document, DocumentProfile } from "@/features/documents/types"

/** Resolve attachment chips from conversation links + full document rows. */
export function documentsFromConversation(
  conversation: ConversationDetail,
  allDocuments: Document[] | undefined
): Document[] {
  const links = conversation.documents || []
  if (!links.length && conversation.document_id) {
    const fallback = (allDocuments || []).find(
      (d) => d.id === conversation.document_id
    )
    return fallback ? [fallback] : []
  }
  if (!links.length) return []
  const byId = new Map((allDocuments || []).map((d) => [d.id, d]))
  return links.map((link) => {
    const full = byId.get(link.id)
    if (full) return full
    return {
      id: link.id,
      filename: link.filename,
      file_type: link.file_type || "csv",
      size_bytes: null,
      profile: link.rag_status
        ? ({ rag_status: link.rag_status } as DocumentProfile)
        : null,
      profiled_at: null,
      columns_configured_at: link.columns_configured_at || null,
      columns: [],
      created_at: conversation.created_at,
    }
  })
}
