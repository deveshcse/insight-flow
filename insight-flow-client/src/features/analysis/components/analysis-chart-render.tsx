"use client"

import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts"

import {
  ChartTooltip,
  TruncatedTick,
  cartesianMargin,
  xAxisProps,
} from "@/features/analysis/components/analysis-chart-axis"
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

  const horizontal = chart.type === "horizontal_bar"
  const stacked = chart.type === "stacked_bar"
  const labelWidths = data.map(
    (row) => Math.min(String(row[xKey] ?? "").length, 18) * 7
  )
  const horizontalLabelWidth = Math.min(
    160,
    Math.max(112, ...(labelWidths.length ? labelWidths : [112]))
  )
  // histogram uses the same bar geometry as bar
  return (
    <BarChart
      data={data}
      margin={
        horizontal ? { ...margin, left: 8 } : margin
      }
      layout={horizontal ? "vertical" : "horizontal"}
      barCategoryGap="18%"
    >
      <CartesianGrid strokeDasharray="3 3" className="stroke-border" />
      {horizontal ? (
        <>
          <XAxis type="number" tick={{ fontSize: 12 }} />
          <YAxis
            type="category"
            dataKey={xKey}
            width={horizontalLabelWidth}
            interval={0}
            tick={(props: {
              x?: string | number
              y?: string | number
              payload?: { value?: unknown }
            }) => (
              <TruncatedTick
                x={props.x}
                y={props.y}
                payload={props.payload}
                maxChars={18}
              />
            )}
          />
        </>
      ) : (
        <>
          <XAxis {...axis} />
          <YAxis tick={{ fontSize: 12 }} width={48} />
        </>
      )}
      <Tooltip content={<ChartTooltip />} />
      {showLegend ? <Legend /> : null}
      {yKeys.map((key, index) => (
        <Bar
          key={key}
          dataKey={key}
          fill={resolveChartColor(chart.series_colors, key, index)}
          stackId={stacked ? "stack" : undefined}
          radius={horizontal ? [0, 6, 6, 0] : [6, 6, 0, 0]}
          maxBarSize={horizontal ? 36 : 64}
          isAnimationActive={animate}
        />
      ))}
    </BarChart>
  )
}
