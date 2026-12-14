import type { ChartSpec } from "@/features/analysis/types"

export function chartSeriesKeys(chart: ChartSpec) {
  const data = chart.data
  const xKey = chart.x_key || Object.keys(data[0] || {})[0] || "name"
  const yKeys =
    chart.y_keys && chart.y_keys.length > 0
      ? chart.y_keys
      : Object.keys(data[0] || {})
          .filter((key) => key !== xKey)
          .slice(0, 3)
  return { data, xKey, yKeys }
}

export function shouldShowLegend(seriesCount: number) {
  return seriesCount > 1
}
