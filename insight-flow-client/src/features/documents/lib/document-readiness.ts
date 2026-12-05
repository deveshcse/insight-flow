import type { Document } from "@/features/documents/types"

export type AskDocumentMode = "csv" | "pdf" | "mixed" | "empty" | "unsupported"

export function documentRagStatus(document: Document): string | null {
  return document.profile?.rag_status ?? null
}

export function isCsvAskReady(document: Document): boolean {
  return (
    document.file_type?.toLowerCase() === "csv" &&
    Boolean(document.columns_configured_at)
  )
}

export function isPdfAskReady(document: Document): boolean {
  return (
    document.file_type?.toLowerCase() === "pdf" &&
    documentRagStatus(document) === "ready"
  )
}

export function isDocumentAskReady(document: Document): boolean {
  return isCsvAskReady(document) || isPdfAskReady(document)
}

export function askModeForDocuments(documents: Document[]): AskDocumentMode {
  if (!documents.length) return "empty"
  const types = new Set(
    documents.map((d) => d.file_type?.toLowerCase() || "unknown")
  )
  if (types.size > 1) return "mixed"
  if (types.has("csv")) return "csv"
  if (types.has("pdf")) return "pdf"
  return "unsupported"
}

export function pdfStatusLabel(document: Document): string {
  const status = documentRagStatus(document)
  if (status === "ready") {
    const pages = document.profile?.page_count
    const chunks = document.profile?.chunk_count
    if (pages != null && chunks != null) {
      return `Ready · ${pages} pages · ${chunks} chunks`
    }
    return "Ready for Q&A"
  }
  if (status === "indexing") return "Indexing…"
  if (status === "needs_ocr") return "OCR needed (unavailable or failed)"
  if (status === "failed") return "Index failed"
  return "Not indexed"
}
