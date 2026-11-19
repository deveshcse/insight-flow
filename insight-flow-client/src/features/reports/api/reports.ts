import { apiClient } from "@/lib/api-client"

import type {
  ReportCreatePayload,
  ReportDetail,
  ReportItem,
  ReportItemCreatePayload,
  ReportItemPatchPayload,
  ReportSummary,
} from "@/features/reports/types"

export async function listReports(): Promise<ReportSummary[]> {
  const { data } = await apiClient.get<ReportSummary[]>("/reports")
  return data
}

export async function createReport(
  payload: ReportCreatePayload
): Promise<ReportSummary> {
  const { data } = await apiClient.post<ReportSummary>("/reports", payload)
  return data
}

export async function getReport(reportId: string): Promise<ReportDetail> {
  const { data } = await apiClient.get<ReportDetail>(`/reports/${reportId}`)
  return data
}

export async function deleteReport(reportId: string): Promise<void> {
  await apiClient.delete(`/reports/${reportId}`)
}

export async function addReportItem(
  reportId: string,
  payload: ReportItemCreatePayload
): Promise<ReportItem> {
  const { data } = await apiClient.post<ReportItem>(
    `/reports/${reportId}/items`,
    payload
  )
  return data
}

export async function patchReportItem(
  reportId: string,
  itemId: string,
  payload: ReportItemPatchPayload
): Promise<ReportItem> {
  const { data } = await apiClient.patch<ReportItem>(
    `/reports/${reportId}/items/${itemId}`,
    payload
  )
  return data
}

export async function deleteReportItem(
  reportId: string,
  itemId: string
): Promise<void> {
  await apiClient.delete(`/reports/${reportId}/items/${itemId}`)
}
