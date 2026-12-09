/** Resolve primary source file from assistant message meta / run result. */
export function sourceDocumentFromMeta(
  meta: Record<string, unknown> | null | undefined
): { documentId: string | null; documentName: string | null } {
  if (!meta) return { documentId: null, documentName: null }

  const used = meta.used_documents
  if (Array.isArray(used) && used.length > 0) {
    const first = used[0]
    if (first && typeof first === "object") {
      const row = first as Record<string, unknown>
      const documentId = String(row.document_id || "").trim() || null
      const documentName = String(row.filename || "").trim() || null
      if (documentId || documentName) {
        return { documentId, documentName }
      }
    }
  }

  return {
    documentId: String(meta.document_id || "").trim() || null,
    documentName: String(meta.filename || "").trim() || null,
  }
}
