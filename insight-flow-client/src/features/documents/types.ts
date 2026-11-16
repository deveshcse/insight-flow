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
  columns: ColumnProfile[]
  sample_rows: Record<string, unknown>[]
}

export type Document = {
  id: string
  filename: string
  file_type: string | null
  size_bytes: number | null
  profile: DocumentProfile | null
  profiled_at: string | null
  created_at: string
}
