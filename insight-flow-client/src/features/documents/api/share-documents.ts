import { apiClient } from "@/lib/api-client"
import type {
  Document,
  PrepareColumnsResponse,
  SaveColumnsRequest,
} from "@/features/documents/types"

function shareDocumentsPath(token: string) {
  return `/analysis/share/${encodeURIComponent(token)}/documents`
}

export async function listShareDocuments(token: string) {
  const { data } = await apiClient.get<Document[]>(shareDocumentsPath(token))
  return data
}

export async function getShareDocument(token: string, documentId: string) {
  const { data } = await apiClient.get<Document>(
    `${shareDocumentsPath(token)}/${documentId}`
  )
  return data
}

export async function uploadShareDocument(
  token: string,
  file: File,
  options?: { onProgress?: (progress: number) => void }
) {
  const formData = new FormData()
  formData.append("file", file)

  const { data } = await apiClient.post<Document>(
    shareDocumentsPath(token),
    formData,
    {
      onUploadProgress: (event) => {
        if (!event.total) return
        const percent = Math.min(
          100,
          Math.round((event.loaded * 100) / event.total)
        )
        options?.onProgress?.(percent)
      },
    }
  )
  return data
}

export async function prepareShareColumns(token: string, documentId: string) {
  const { data } = await apiClient.post<PrepareColumnsResponse>(
    `${shareDocumentsPath(token)}/${documentId}/prepare-columns`
  )
  return data
}

export async function saveShareColumns(
  token: string,
  documentId: string,
  payload: SaveColumnsRequest
) {
  const { data } = await apiClient.put<Document>(
    `${shareDocumentsPath(token)}/${documentId}/columns`,
    payload
  )
  return data
}
