import { apiClient } from "@/lib/api-client"
import type {
  Document,
  DocumentColumn,
  DocumentRowsResponse,
  PrepareColumnsResponse,
  SaveColumnsRequest,
  SaveFileProfileRequest,
} from "@/features/documents/types"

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

export async function prepareColumns(documentId: string) {
  const { data } = await apiClient.post<PrepareColumnsResponse>(
    `/documents/${documentId}/prepare-columns`
  )
  return data
}

export async function saveColumns(
  documentId: string,
  payload: SaveColumnsRequest
) {
  const { data } = await apiClient.put<Document>(
    `/documents/${documentId}/columns`,
    payload
  )
  return data
}

export async function listColumns(documentId: string) {
  const { data } = await apiClient.get<DocumentColumn[]>(
    `/documents/${documentId}/columns`
  )
  return data
}

export async function deleteDocument(documentId: string) {
  await apiClient.delete(`/documents/${documentId}`)
}

export async function listDocumentRows(
  documentId: string,
  opts?: {
    offset?: number
    limit?: number
    status?: "all" | "keep" | "ignore"
  }
) {
  const { data } = await apiClient.get<DocumentRowsResponse>(
    `/documents/${documentId}/rows`,
    {
      params: {
        offset: opts?.offset ?? 0,
        limit: opts?.limit ?? 100,
        status: opts?.status ?? "all",
      },
    }
  )
  return data
}

export async function saveFileProfile(
  documentId: string,
  payload: SaveFileProfileRequest
) {
  const { data } = await apiClient.put<Document>(
    `/documents/${documentId}/file-profile`,
    payload
  )
  return data
}
