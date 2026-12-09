"use client"

import { useState } from "react"
import { useRouter } from "next/navigation"
import { isAxiosError } from "axios"
import { toast } from "sonner"

import { useShareSession } from "@/features/analysis/share-session"
import type { ChartSpec } from "@/features/analysis/types"
import {
  useReportMutations,
  useReports,
} from "@/features/reports/hooks/use-reports"
import {
  useSharedReportMutations,
  useSharedReports,
} from "@/features/reports/hooks/use-share-report-mutations"
import { reportHasChart } from "@/features/reports/lib/chart-membership"
import { resolveChartReportTitle } from "@/features/reports/lib/title"

type UseAddChartToReportArgs = {
  chart: ChartSpec
  question?: string | null
  conversationId?: string | null
  messageId?: string | null
  explorerCode?: string | null
  documentId?: string | null
  documentName?: string | null
  menuOpen: boolean
}

function isAlreadyAddedError(error: unknown): boolean {
  return isAxiosError(error) && error.response?.status === 409
}

export function useAddChartToReport({
  chart,
  question,
  conversationId,
  messageId,
  explorerCode,
  documentId,
  documentName,
  menuOpen,
}: UseAddChartToReportArgs) {
  const router = useRouter()
  const share = useShareSession()
  const shareToken = share?.shareToken ?? null
  const [pendingReportId, setPendingReportId] = useState<string | null>(null)

  const ownedReports = useReports(menuOpen && !shareToken)
  const sharedReports = useSharedReports(
    shareToken,
    menuOpen && Boolean(shareToken)
  )
  const ownedMutations = useReportMutations()
  const sharedMutations = useSharedReportMutations(shareToken || "")

  const reports = shareToken
    ? sharedReports.data || []
    : ownedReports.data || []
  const isLoading = shareToken
    ? sharedReports.isLoading
    : ownedReports.isLoading
  const create = shareToken ? sharedMutations.create : ownedMutations.create
  const addItem = shareToken ? sharedMutations.addItem : ownedMutations.addItem
  const busy = create.isPending || addItem.isPending
  const chartId = (chart.id || "").trim() || null

  const addTo = async (reportId: string, reportTitle: string) => {
    const target = reports.find((report) => report.id === reportId)
    if (target && reportHasChart(target, messageId, chartId)) {
      toast.message(`Already added to ${reportTitle}`)
      return false
    }
    setPendingReportId(reportId)
    try {
      await addItem.mutateAsync({
        reportId,
        payload: {
          title: resolveChartReportTitle(chart, question),
          question: question || null,
          chart,
          chart_id: chartId,
          document_id: documentId || null,
          document_name: documentName || null,
          explorer_code: explorerCode?.trim() || null,
          conversation_id: conversationId || null,
          message_id: messageId || null,
        },
      })
      if (shareToken) {
        toast.success(`Added to ${reportTitle}`)
      } else {
        toast.success(`Added to ${reportTitle}`, {
          action: {
            label: "Open",
            onClick: () => router.push(`/app/reports/${reportId}`),
          },
        })
      }
      return true
    } catch (error) {
      if (isAlreadyAddedError(error)) {
        toast.message(`Already added to ${reportTitle}`)
      } else {
        toast.error("Could not add chart to report")
      }
      return false
    } finally {
      setPendingReportId(null)
    }
  }

  const createAndAdd = async (newTitle: string) => {
    const title =
      newTitle.trim() ||
      resolveChartReportTitle(chart, question) ||
      "Untitled report"
    try {
      const report = await create.mutateAsync({ title })
      return await addTo(report.id, report.title)
    } catch {
      toast.error("Could not create report")
      return false
    }
  }

  return {
    reports,
    isLoading,
    busy,
    hasReports: reports.length > 0,
    pendingReportId,
    addTo,
    createAndAdd,
  }
}
