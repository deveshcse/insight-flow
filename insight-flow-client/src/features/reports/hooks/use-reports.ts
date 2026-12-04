"use client"

import { useMutation, useQueryClient } from "@tanstack/react-query"

import { useAuthenticatedQuery } from "@/hooks/use-authenticated-query"
import {
  addReportItem,
  createReport,
  deleteReport,
  deleteReportItem,
  getReport,
  listReports,
  patchReportItem,
} from "@/features/reports/api/reports"
import { reportKeys } from "@/features/reports/api/query-keys"
import type {
  ReportCreatePayload,
  ReportDetail,
  ReportItemCreatePayload,
  ReportItemPatchPayload,
  ReportSummary,
} from "@/features/reports/types"

export function useReports(enabled = true) {
  return useAuthenticatedQuery<ReportSummary[]>(() => ({
    queryKey: reportKeys.lists(),
    queryFn: listReports,
    enabled,
    staleTime: 30_000,
  }))
}

export function useReport(reportId: string | null | undefined) {
  return useAuthenticatedQuery<ReportDetail>(() => ({
    queryKey: reportKeys.detail(reportId || "none"),
    queryFn: () => getReport(reportId!),
    enabled: Boolean(reportId),
    staleTime: 15_000,
  }))
}

export function useReportMutations() {
  const queryClient = useQueryClient()

  const invalidate = async (reportId?: string) => {
    await queryClient.invalidateQueries({ queryKey: reportKeys.lists() })
    if (reportId) {
      await queryClient.invalidateQueries({
        queryKey: reportKeys.detail(reportId),
      })
    }
  }

  const create = useMutation({
    mutationFn: (payload: ReportCreatePayload) => createReport(payload),
    onSuccess: async () => {
      await invalidate()
    },
  })

  const removeReport = useMutation({
    mutationFn: (reportId: string) => deleteReport(reportId),
    onSuccess: async (_data, reportId) => {
      await invalidate(reportId)
    },
  })

  const addItem = useMutation({
    mutationFn: ({
      reportId,
      payload,
    }: {
      reportId: string
      payload: ReportItemCreatePayload
    }) => addReportItem(reportId, payload),
    onSuccess: async (_data, vars) => {
      await invalidate(vars.reportId)
    },
  })

  const patchItem = useMutation({
    mutationFn: ({
      reportId,
      itemId,
      payload,
    }: {
      reportId: string
      itemId: string
      payload: ReportItemPatchPayload
    }) => patchReportItem(reportId, itemId, payload),
    onMutate: async ({ reportId, itemId, payload }) => {
      const key = reportKeys.detail(reportId)
      await queryClient.cancelQueries({ queryKey: key })
      const previous = queryClient.getQueryData<ReportDetail>(key)
      if (previous) {
        queryClient.setQueryData<ReportDetail>(key, {
          ...previous,
          items: previous.items.map((item) =>
            item.id === itemId
              ? {
                  ...item,
                  show_question:
                    payload.show_question ?? item.show_question,
                  title: payload.title ?? item.title,
                }
              : item
          ),
        })
      }
      return { previous, reportId }
    },
    onError: (_err, _vars, context) => {
      if (context?.previous) {
        queryClient.setQueryData(
          reportKeys.detail(context.reportId),
          context.previous
        )
      }
    },
    onSettled: (_data, _err, vars) => {
      // Background refresh — UI already updated optimistically.
      void queryClient.invalidateQueries({
        queryKey: reportKeys.detail(vars.reportId),
      })
    },
  })

  const removeItem = useMutation({
    mutationFn: ({
      reportId,
      itemId,
    }: {
      reportId: string
      itemId: string
    }) => deleteReportItem(reportId, itemId),
    onSuccess: async (_data, vars) => {
      await invalidate(vars.reportId)
    },
  })

  return { create, removeReport, addItem, patchItem, removeItem }
}
