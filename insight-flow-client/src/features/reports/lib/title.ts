import type { ChartSpec } from "@/features/analysis/types"

/** Prefer chart.title; otherwise a short title from the associated question. */
export function resolveChartReportTitle(
  chart: ChartSpec,
  question?: string | null
): string {
  const fromChart = (chart.title || "").trim()
  if (fromChart) return fromChart.slice(0, 255)
  const fromQuestion = (question || "").trim()
  if (fromQuestion) {
    return (
      fromQuestion.length > 80
        ? `${fromQuestion.slice(0, 77)}...`
        : fromQuestion
    ).slice(0, 255)
  }
  return `${chart.type.charAt(0).toUpperCase()}${chart.type.slice(1)} chart`
}
