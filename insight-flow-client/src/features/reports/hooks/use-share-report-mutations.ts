"use client"

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"

import { reportKeys } from "@/features/reports/api/query-keys"
import {
  addSharedReportItem,
  createSharedReport,
  listSharedReports,
} from "@/features/reports/api/share-reports"
import type {
  ReportCreatePayload,
  ReportItemCreatePayload,
  ReportSummary,
} from "@/features/reports/types"

export function sharedReportKeys(shareToken: string) {
  return {
    lists: () => [...reportKeys.all, "shared", shareToken, "list"] as const,
  }
}

export function useSharedReports(shareToken: string | null, enabled = true) {
  return useQuery<ReportSummary[]>({
    queryKey: sharedReportKeys(shareToken || "none").lists(),
    queryFn: () => listSharedReports(shareToken!),
    enabled: Boolean(shareToken) && enabled,
    staleTime: 15_000,
  })
}

export function useSharedReportMutations(shareToken: string) {
  const queryClient = useQueryClient()
  const listKey = sharedReportKeys(shareToken).lists()

  const create = useMutation({
    mutationFn: (payload: ReportCreatePayload) =>
      createSharedReport(shareToken, payload),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: listKey })
    },
  })

  const addItem = useMutation({
    mutationFn: ({
      reportId,
      payload,
    }: {
      reportId: string
      payload: ReportItemCreatePayload
    }) => addSharedReportItem(shareToken, reportId, payload),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: listKey })
    },
  })

  return { create, addItem }
}
