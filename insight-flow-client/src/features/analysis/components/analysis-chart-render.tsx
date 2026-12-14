"use client"

import {
  Area,
  AreaChart,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  Tooltip,
  XAxis,
  YAxis,
  CartesianGrid,
} from "recharts"

import {
  ChartTooltip,
  cartesianMargin,
  xAxisProps,
} from "@/features/analysis/components/analysis-chart-axis"
import { renderBarChart } from "@/features/analysis/components/analysis-chart-bars"
import { renderScatterChart } from "@/features/analysis/components/analysis-chart-scatter"
import { ChartDataTable } from "@/features/analysis/components/analysis-chart-table"
import { renderWaterfallChart } from "@/features/analysis/components/analysis-chart-waterfall"
import {
  chartSeriesKeys,
  shouldShowLegend,
} from "@/features/analysis/lib/chart-series"
import { resolveChartColor } from "@/features/analysis/lib/resolve-chart-color"
import type { ChartSpec } from "@/features/analysis/types"

export { ChartDataTable }

export function renderChart(
  chart: ChartSpec,
  options?: { animate?: boolean }
) {
  const animate = options?.animate !== false

  if (chart.type === "scatter") {
    return renderScatterChart(chart, options)
  }
  if (chart.type === "waterfall") {
    return renderWaterfallChart(chart, options)
  }
  if (
    chart.type === "bar" ||
    chart.type === "stacked_bar" ||
    chart.type === "horizontal_bar" ||
    chart.type === "histogram"
  ) {
    return renderBarChart(chart, options)
  }

  const { data, xKey, yKeys } = chartSeriesKeys(chart)
  const axis = xAxisProps(data, xKey)
  const margin = cartesianMargin(data)
  const showLegend = shouldShowLegend(
    chart.type === "pie" ? data.length : yKeys.length
  )

  if (chart.type === "pie") {
    const nameKey = chart.name_key || xKey
    const valueKey = chart.value_key || yKeys[0] || "value"
    return (
      <PieChart>
        <Pie
          data={data}
          dataKey={valueKey}
          nameKey={nameKey}
          cx="50%"
          cy="50%"
          outerRadius="75%"
          isAnimationActive={animate}
        >
          {data.map((row, index) => (
            <Cell
              key={index}
              fill={resolveChartColor(
                chart.series_colors,
                String(row[nameKey] ?? index),
                index
              )}
            />
          ))}
        </Pie>
        <Tooltip content={<ChartTooltip />} />
        {showLegend ? <Legend /> : null}
      </PieChart>
    )
  }

  if (chart.type === "line") {
    return (
      <LineChart data={data} margin={margin}>
        <CartesianGrid strokeDasharray="3 3" className="stroke-border" />
        <XAxis {...axis} />
        <YAxis tick={{ fontSize: 12 }} width={48} />
        <Tooltip content={<ChartTooltip />} />
        {showLegend ? <Legend /> : null}
        {yKeys.map((key, index) => (
          <Line
            key={key}
            type="monotone"
            dataKey={key}
            stroke={resolveChartColor(chart.series_colors, key, index)}
            strokeWidth={2}
            dot={false}
            isAnimationActive={animate}
          />
        ))}
      </LineChart>
    )
  }

  if (chart.type === "area") {
    return (
      <AreaChart data={data} margin={margin}>
        <CartesianGrid strokeDasharray="3 3" className="stroke-border" />
        <XAxis {...axis} />
        <YAxis tick={{ fontSize: 12 }} width={48} />
        <Tooltip content={<ChartTooltip />} />
        {showLegend ? <Legend /> : null}
        {yKeys.map((key, index) => (
          <Area
            key={key}
            type="monotone"
            dataKey={key}
            stroke={resolveChartColor(chart.series_colors, key, index)}
            fill={resolveChartColor(chart.series_colors, key, index)}
            fillOpacity={0.25}
            isAnimationActive={animate}
          />
        ))}
      </AreaChart>
    )
  }

  return renderBarChart(chart, options)
}
