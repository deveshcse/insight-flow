import { apiClient } from "@/lib/api-client"
import type { Document } from "@/features/documents/types"

export async function listDocuments() {
  const { data } = await apiClient.get<Document[]>("/documents")
  return data
}

export async function uploadDocument(file: File) {
  const formData = new FormData()
  formData.append("file", file)

  const { data } = await apiClient.post<Document>("/documents", formData, {
    // Let the browser set multipart boundary (overrides JSON default).
    headers: { "Content-Type": undefined },
  })
  return data
}

export async function deleteDocument(documentId: string) {
  await apiClient.delete(`/documents/${documentId}`)
}
