import axios from "axios"

import { env } from "@/config/env"
import type {
  ReportCreatePayload,
  ReportItem,
  ReportItemCreatePayload,
  ReportSummary,
} from "@/features/reports/types"

function shareReportsUrl(token: string, suffix = ""): string {
  return `${env.NEXT_PUBLIC_API_URL}/analysis/share/${encodeURIComponent(token)}/reports${suffix}`
}

export async function listSharedReports(
  shareToken: string
): Promise<ReportSummary[]> {
  const { data } = await axios.get<ReportSummary[]>(
    shareReportsUrl(shareToken)
  )
  return data
}

export async function createSharedReport(
  shareToken: string,
  payload: ReportCreatePayload
): Promise<ReportSummary> {
  const { data } = await axios.post<ReportSummary>(
    shareReportsUrl(shareToken),
    payload
  )
  return data
}

export async function addSharedReportItem(
  shareToken: string,
  reportId: string,
  payload: ReportItemCreatePayload
): Promise<ReportItem> {
  const { data } = await axios.post<ReportItem>(
    shareReportsUrl(shareToken, `/${reportId}/items`),
    payload
  )
  return data
}
