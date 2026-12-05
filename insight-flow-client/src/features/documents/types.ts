export type ColumnProfile = {
  name: string
  dtype: string
  null_count: number
  null_pct: number
  unique_count: number
  sample_values: unknown[]
}

export type FileProfileVerdict = {
  analysis_status?: "ready" | "partial" | "blocked"
  usable_row_ranges?: { start: number; end: number }[]
  ignored_row_ranges?: { start: number; end: number }[]
  findings?: string[]
  data_handling?: string
  needs_user_confirm?: boolean
  assumptions?: string[]
  rows_before?: number
  rows_after?: number
  document_parts?: number
  parts_sent?: number
  profile_batches?: number
}

export type RagStatus = "indexing" | "ready" | "failed" | "needs_ocr"

export type DocumentProfile = {
  format: string
  row_count: number
  column_count: number
  duplicate_row_count: number
  notes?: string[]
  warnings?: string[]
  long_format?: Record<string, unknown> | null
  columns: ColumnProfile[]
  sample_rows: Record<string, unknown>[]
  profile_text?: string | null
  /** Analyst notes from column review (business meaning, join keys, quirks). */
  user_context?: string | null
  /** Cached STEP 0 structure verdict (set during prepare-columns). */
  file_profile?: FileProfileVerdict | null
  /** PDF RAG index metadata (text + optional Gemini OCR). */
  page_count?: number | null
  chunk_count?: number | null
  thin_page_count?: number | null
  needs_ocr_page_count?: number | null
  empty_page_count?: number | null
  ocr_pages_succeeded?: number | null
  ocr_pages_failed?: number | null
  rag_status?: RagStatus | null
  rag_error?: string | null
}

export type EmptyFillStrategy =
  | "leave"
  | "constant"
  | "mean"
  | "median"
  | "mode"
  | "zero"
  | "empty_string"
  | "other"

export type DocumentColumn = {
  id?: string | null
  position: number
  original_name: string
  display_name: string
  description: string | null
  dtype: string | null
  role: string | null
  null_count: number
  unique_count: number
  sample_values: unknown[]
  is_ignored: boolean
  ignore_reason: string | null
  empty_fill_strategy?: EmptyFillStrategy
  empty_fill_value?: string | null
}

export type Document = {
  id: string
  filename: string
  file_type: string | null
  size_bytes: number | null
  profile: DocumentProfile | null
  profiled_at: string | null
  columns_configured_at: string | null
  columns: DocumentColumn[]
  created_at: string
}

export type PrepareColumnsResponse = {
  document_id: string
  filename: string
  profile: DocumentProfile
  columns: DocumentColumn[]
}

export type SaveColumnsRequest = {
  columns: DocumentColumn[]
  profile?: DocumentProfile | null
}
