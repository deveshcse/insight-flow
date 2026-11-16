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

export type UploadDocumentOptions = {
  onProgress?: (progress: number) => void
}

export async function uploadDocument(
  file: File,
  options?: UploadDocumentOptions
) {
  const formData = new FormData()
  formData.append("file", file)

  const { data } = await apiClient.post<Document>("/documents", formData, {
    onUploadProgress: (event) => {
      if (!event.total) return
      const percent = Math.min(
        100,
        Math.round((event.loaded * 100) / event.total)
      )
      options?.onProgress?.(percent)
    },
  })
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
