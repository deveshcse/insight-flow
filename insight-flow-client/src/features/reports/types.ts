import type { ChartSpec } from "@/features/analysis/types"

export type ReportSummary = {
  id: string
  title: string
  created_at: string
  updated_at: string
  item_count: number
}

export type ReportItem = {
  id: string
  report_id: string
  position: number
  title: string
  question: string | null
  show_question: boolean
  chart: ChartSpec
  explorer_code: string | null
  conversation_id: string | null
  message_id: string | null
  created_at: string
}

export type ReportDetail = {
  id: string
  title: string
  created_at: string
  updated_at: string
  items: ReportItem[]
}

export type ReportCreatePayload = {
  title: string
}

export type ReportItemCreatePayload = {
  title: string
  question?: string | null
  chart: ChartSpec
  explorer_code?: string | null
  conversation_id?: string | null
  message_id?: string | null
}

export type ReportItemPatchPayload = {
  show_question?: boolean
  title?: string
}
