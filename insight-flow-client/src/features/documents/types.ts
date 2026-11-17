export type ColumnProfile = {
  name: string
  dtype: string
  null_count: number
  null_pct: number
  unique_count: number
  sample_values: unknown[]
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
