"use client"

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"

import {
  createDataSource,
  createSchedule,
  deleteDataSource,
  deleteSchedule,
  fetchDataSourceSchema,
  getDataSource,
  listDataSources,
  listScheduleRuns,
  listSchedules,
  probeDataSourceConnection,
  runScheduleNow,
  suggestScheduleQuestions,
  testDataSource,
  updateSchedule,
} from "@/features/data-sources/api/data-sources"
import type {
  DataSourceConnectionProbePayload,
  DataSourceCreatePayload,
  ReportScheduleCreatePayload,
  ReportScheduleUpdatePayload,
} from "@/features/data-sources/types"

const keys = {
  all: ["data-sources"] as const,
  one: (id: string) => ["data-sources", id] as const,
  schema: (id: string) => ["data-sources", id, "schema"] as const,
  schedules: (id: string) => ["data-sources", id, "schedules"] as const,
  runs: (scheduleId: string) => ["schedule-runs", scheduleId] as const,
}

export function useDataSources() {
  return useQuery({ queryKey: keys.all, queryFn: listDataSources })
}

export function useDataSource(id: string) {
  return useQuery({
    queryKey: keys.one(id),
    queryFn: () => getDataSource(id),
    enabled: Boolean(id),
  })
}

export function useCreateDataSource() {
  const client = useQueryClient()
  return useMutation({
    mutationFn: (payload: DataSourceCreatePayload) => createDataSource(payload),
    onSuccess: (created) => {
      client.setQueryData(keys.one(created.id), created)
      void client.invalidateQueries({ queryKey: keys.all })
    },
  })
}

export function useProbeDataSourceConnection() {
  return useMutation({
    mutationFn: (payload: DataSourceConnectionProbePayload) =>
      probeDataSourceConnection(payload),
  })
}

export function useDeleteDataSource() {
  const client = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => deleteDataSource(id),
    onSuccess: () => client.invalidateQueries({ queryKey: keys.all }),
  })
}

export function useTestDataSource(id: string) {
  const client = useQueryClient()
  return useMutation({
    mutationFn: () => testDataSource(id),
    onSuccess: () => client.invalidateQueries({ queryKey: keys.one(id) }),
  })
}

export function useDataSourceSchema(id: string, enabled = false) {
  return useQuery({
    queryKey: keys.schema(id),
    queryFn: () => fetchDataSourceSchema(id),
    enabled: Boolean(id) && enabled,
  })
}

export function useSchedules(dataSourceId: string) {
  return useQuery({
    queryKey: keys.schedules(dataSourceId),
    queryFn: () => listSchedules(dataSourceId),
    enabled: Boolean(dataSourceId),
  })
}

export function useCreateSchedule(dataSourceId: string) {
  const client = useQueryClient()
  return useMutation({
    mutationFn: (payload: ReportScheduleCreatePayload) =>
      createSchedule(dataSourceId, payload),
    onSuccess: () =>
      client.invalidateQueries({ queryKey: keys.schedules(dataSourceId) }),
  })
}

export function useUpdateSchedule(dataSourceId: string) {
  const client = useQueryClient()
  return useMutation({
    mutationFn: ({
      scheduleId,
      payload,
    }: {
      scheduleId: string
      payload: ReportScheduleUpdatePayload
    }) => updateSchedule(scheduleId, payload),
    onSuccess: () =>
      client.invalidateQueries({ queryKey: keys.schedules(dataSourceId) }),
  })
}

export function useDeleteSchedule(dataSourceId: string) {
  const client = useQueryClient()
  return useMutation({
    mutationFn: (scheduleId: string) => deleteSchedule(scheduleId),
    onSuccess: () =>
      client.invalidateQueries({ queryKey: keys.schedules(dataSourceId) }),
  })
}

export function useRunScheduleNow(dataSourceId: string) {
  const client = useQueryClient()
  return useMutation({
    mutationFn: (scheduleId: string) => runScheduleNow(scheduleId),
    onSuccess: (_data, scheduleId) => {
      client.invalidateQueries({ queryKey: keys.schedules(dataSourceId) })
      client.invalidateQueries({ queryKey: keys.runs(scheduleId) })
      client.invalidateQueries({ queryKey: ["reports"] })
    },
  })
}

export function useScheduleRuns(scheduleId: string, enabled = true) {
  return useQuery({
    queryKey: keys.runs(scheduleId),
    queryFn: () => listScheduleRuns(scheduleId),
    enabled: Boolean(scheduleId) && enabled,
  })
}

export function useSuggestQuestions(dataSourceId: string) {
  return useMutation({
    mutationFn: () => suggestScheduleQuestions(dataSourceId),
  })
}
