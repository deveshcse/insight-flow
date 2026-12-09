import type { ReportChartRef, ReportSummary } from "@/features/reports/types"

/** True when this report already holds the message+chart pair. */
export function reportHasChart(
  report: ReportSummary,
  messageId: string | null | undefined,
  chartId: string | null | undefined
): boolean {
  const message = (messageId || "").trim()
  const chart = (chartId || "").trim()
  if (!message || !chart) return false
  const refs: ReportChartRef[] = report.chart_refs || []
  return refs.some(
    (ref) => ref.message_id === message && ref.chart_id === chart
  )
}

/** True when any listed report already holds the message+chart pair. */
export function chartIsOnAnyReport(
  reports: ReportSummary[],
  messageId: string | null | undefined,
  chartId: string | null | undefined
): boolean {
  return reports.some((report) => reportHasChart(report, messageId, chartId))
}

/** True when at least one report does not yet hold the message+chart pair. */
export function chartCanAddToMoreReports(
  reports: ReportSummary[],
  messageId: string | null | undefined,
  chartId: string | null | undefined
): boolean {
  if (!reports.length) return true
  return reports.some((report) => !reportHasChart(report, messageId, chartId))
}
