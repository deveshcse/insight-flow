"use client"

import {
  CartesianGrid,
  Legend,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
  ZAxis,
} from "recharts"

import {
  ChartTooltip,
  cartesianMargin,
} from "@/features/analysis/components/analysis-chart-axis"
import { chartSeriesKeys } from "@/features/analysis/lib/chart-series"
import { resolveChartColor } from "@/features/analysis/lib/resolve-chart-color"
import type { ChartSpec } from "@/features/analysis/types"

export function renderScatterChart(
  chart: ChartSpec,
  options?: { animate?: boolean }
) {
  const animate = options?.animate !== false
  const { data, xKey, yKeys } = chartSeriesKeys(chart)
  const yKey = yKeys[0] || "value"
  const color = resolveChartColor(chart.series_colors, yKey, 0)
  const margin = cartesianMargin(data)

  return (
    <ScatterChart data={data} margin={margin}>
      <CartesianGrid strokeDasharray="3 3" className="stroke-border" />
      <XAxis
        dataKey={xKey}
        type="number"
        name={xKey}
        tick={{ fontSize: 12 }}
      />
      <YAxis
        dataKey={yKey}
        type="number"
        name={yKey}
        tick={{ fontSize: 12 }}
        width={48}
      />
      <ZAxis range={[60, 60]} />
      <Tooltip content={<ChartTooltip />} cursor={{ strokeDasharray: "3 3" }} />
      <Legend />
      <Scatter
        name={yKey}
        data={data}
        fill={color}
        isAnimationActive={animate}
      />
    </ScatterChart>
  )
}
