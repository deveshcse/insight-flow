import type { ChartSpec } from "@/features/analysis/types"

export type ReportChartRef = {
  message_id: string
  chart_id: string
}

export type ReportSummary = {
  id: string
  title: string
  created_at: string
  updated_at: string
  item_count: number
  chart_refs?: ReportChartRef[]
}

export type ReportItem = {
  id: string
  report_id: string
  position: number
  title: string
  question: string | null
  show_question: boolean
  chart: ChartSpec
  chart_id: string | null
  document_id: string | null
  document_name: string | null
  data_source_id?: string | null
  data_source_name?: string | null
  answer_markdown?: string | null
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
  chart_id?: string | null
  document_id?: string | null
  document_name?: string | null
  explorer_code?: string | null
  conversation_id?: string | null
  message_id?: string | null
}

export type ReportItemPatchPayload = {
  show_question?: boolean
  title?: string
}
