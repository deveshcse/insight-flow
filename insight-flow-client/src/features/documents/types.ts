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
  /** Cached STEP 0 full-file usability verdict (set during prepare-columns). */
  file_profile?: FileProfileVerdict | null
}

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

export type DocumentRow = {
  row_index: number
  status: "keep" | "ignore"
  values: Record<string, unknown>
}

export type DocumentRowStatusFilter = "all" | "keep" | "ignore"

export type DocumentRowsResponse = {
  document_id: string
  filename: string
  columns: string[]
  total_rows: number
  offset: number
  limit: number
  kept: number
  ignored: number
  status_filter?: DocumentRowStatusFilter
  file_row_count?: number | null
  analysis_status?: string | null
  data_handling?: string | null
  rows: DocumentRow[]
}

export type SaveFileProfileRequest = {
  usable_row_ranges: { start: number; end: number }[]
  ignored_row_ranges: { start: number; end: number }[]
  analysis_status?: "ready" | "partial" | "blocked" | null
  data_handling?: string | null
  needs_user_confirm?: boolean | null
}
