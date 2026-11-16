import { apiClient } from "@/lib/api-client"
import type { Document } from "@/features/documents/types"

export async function listDocuments() {
  const { data } = await apiClient.get<Document[]>("/documents")
  return data
}

export async function getDocument(documentId: string) {
  const { data } = await apiClient.get<Document>(`/documents/${documentId}`)
  return data
}

export async function uploadDocument(file: File) {
  const formData = new FormData()
  formData.append("file", file)

  const { data } = await apiClient.post<Document>("/documents", formData)
  return data
}

export async function profileDocument(documentId: string) {
  const { data } = await apiClient.post<Document>(
    `/documents/${documentId}/profile`
  )
  return data
}

export async function deleteDocument(documentId: string) {
  await apiClient.delete(`/documents/${documentId}`)
}
