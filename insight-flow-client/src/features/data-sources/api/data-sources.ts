import { apiClient } from "@/lib/api-client"

import type {
  DataSource,
  DataSourceCreatePayload,
  ReportSchedule,
  ReportScheduleCreatePayload,
  ScheduleRun,
  SchemaTable,
} from "@/features/data-sources/types"

export async function listDataSources(): Promise<DataSource[]> {
  const { data } = await apiClient.get<DataSource[]>("/data-sources")
  return data
}

export async function createDataSource(
  payload: DataSourceCreatePayload
): Promise<DataSource> {
  const { data } = await apiClient.post<DataSource>("/data-sources", payload)
  return data
}

export async function getDataSource(id: string): Promise<DataSource> {
  const { data } = await apiClient.get<DataSource>(`/data-sources/${id}`)
  return data
}

export async function deleteDataSource(id: string): Promise<void> {
  await apiClient.delete(`/data-sources/${id}`)
}

export async function testDataSource(
  id: string
): Promise<{ ok: boolean; server_version?: string | null; detail?: string | null }> {
  const { data } = await apiClient.post(`/data-sources/${id}/test`)
  return data
}

export async function fetchDataSourceSchema(
  id: string
): Promise<{ tables: SchemaTable[] }> {
  const { data } = await apiClient.get<{ tables: SchemaTable[] }>(
    `/data-sources/${id}/schema`
  )
  return data
}

export async function suggestScheduleQuestions(
  id: string
): Promise<{ questions: string[] }> {
  const { data } = await apiClient.post<{ questions: string[] }>(
    `/data-sources/${id}/suggest-questions`
  )
  return data
}

export async function listSchedules(
  dataSourceId: string
): Promise<ReportSchedule[]> {
  const { data } = await apiClient.get<ReportSchedule[]>(
    `/data-sources/${dataSourceId}/schedules`
  )
  return data
}

export async function createSchedule(
  dataSourceId: string,
  payload: ReportScheduleCreatePayload
): Promise<ReportSchedule> {
  const { data } = await apiClient.post<ReportSchedule>(
    `/data-sources/${dataSourceId}/schedules`,
    payload
  )
  return data
}

export async function deleteSchedule(scheduleId: string): Promise<void> {
  await apiClient.delete(`/data-sources/schedules/${scheduleId}`)
}

export async function runScheduleNow(
  scheduleId: string
): Promise<ScheduleRun> {
  const { data } = await apiClient.post<ScheduleRun>(
    `/data-sources/schedules/${scheduleId}/run-now`
  )
  return data
}

export async function listScheduleRuns(
  scheduleId: string
): Promise<ScheduleRun[]> {
  const { data } = await apiClient.get<ScheduleRun[]>(
    `/data-sources/schedules/${scheduleId}/runs`
  )
  return data
}
