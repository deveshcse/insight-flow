export type DataSource = {
  id: string
  name: string
  engine: string
  host: string
  port: number
  database_name: string
  username: string
  ssl_mode: string
  last_tested_at: string | null
  last_test_ok: boolean | null
  created_at: string
  updated_at: string
}

export type DataSourceCreatePayload = {
  name: string
  host: string
  port: number
  database_name: string
  username: string
  password: string
  ssl_mode?: string
  engine?: "postgres"
}

export type DataSourceConnectionProbePayload = {
  host: string
  port: number
  database_name: string
  username: string
  password: string
  ssl_mode?: string
  engine?: "postgres"
}

export type DataSourceTestResult = {
  ok: boolean
  server_version?: string | null
  detail?: string | null
}

export type SchemaColumn = {
  name: string
  data_type: string
  nullable: boolean
  null_fraction?: number | null
  distinct_count?: number | null
  min_value?: string | null
  max_value?: string | null
  sample_values?: string[]
}

export type SchemaTable = {
  name: string
  columns: SchemaColumn[]
  row_count?: number | null
  profiled?: boolean
  profile_error?: string | null
}

export type DataSourceSchemaResponse = {
  tables: SchemaTable[]
  cached: boolean
}

export type ReportSchedule = {
  id: string
  data_source_id: string
  name: string
  frequency: "daily" | "weekly" | "monthly" | string
  time_utc: string
  weekday: number | null
  day_of_month: number | null
  enabled: boolean
  next_run_at: string | null
  last_run_at: string | null
  created_at: string
  updated_at: string
  questions: { id: string; position: number; question: string }[]
}

export type ReportScheduleCreatePayload = {
  name: string
  frequency: "daily" | "weekly" | "monthly"
  time_utc: string
  weekday?: number | null
  day_of_month?: number | null
  enabled?: boolean
  questions: { question: string }[]
}

export type ReportScheduleUpdatePayload = {
  name?: string
  frequency?: "daily" | "weekly" | "monthly"
  time_utc?: string
  weekday?: number | null
  day_of_month?: number | null
  enabled?: boolean
  questions?: { question: string }[]
}

export type ScheduleRun = {
  id: string
  status: string
  started_at: string
  finished_at: string | null
  report_id: string | null
  error: string | null
}
