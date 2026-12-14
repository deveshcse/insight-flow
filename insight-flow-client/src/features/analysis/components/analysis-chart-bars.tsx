"use client"

import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts"

import {
  ChartTooltip,
  TruncatedTick,
  cartesianMargin,
  horizontalCategoryMaxChars,
  horizontalCategoryWidth,
  xAxisProps,
} from "@/features/analysis/components/analysis-chart-axis"
import {
  chartSeriesKeys,
  shouldShowLegend,
} from "@/features/analysis/lib/chart-series"
import { resolveChartColor } from "@/features/analysis/lib/resolve-chart-color"
import type { ChartSpec } from "@/features/analysis/types"

function compactTick(value: number) {
  if (Math.abs(value) >= 1000) {
    return `${(value / 1000).toFixed(value % 1000 === 0 ? 0 : 1)}k`
  }
  return String(value)
}

/** Bar / stacked / horizontal / histogram. */
export function renderBarChart(
  chart: ChartSpec,
  options?: { animate?: boolean }
) {
  const animate = options?.animate !== false
  const { data, xKey, yKeys } = chartSeriesKeys(chart)
  const axis = xAxisProps(data, xKey)
  const margin = cartesianMargin(data)
  const showLegend = shouldShowLegend(yKeys.length)
  const horizontal = chart.type === "horizontal_bar"
  const stacked = chart.type === "stacked_bar"
  const categoryWidth = horizontal
    ? horizontalCategoryWidth(data, xKey)
    : 0
  const categoryMaxChars = horizontal
    ? horizontalCategoryMaxChars(categoryWidth)
    : 18

  return (
    <BarChart
      data={data}
      margin={
        horizontal
          ? { top: margin.top, right: 20, left: 4, bottom: margin.bottom }
          : margin
      }
      layout={horizontal ? "vertical" : "horizontal"}
      barCategoryGap="22%"
    >
      <CartesianGrid
        strokeDasharray="3 3"
        className="stroke-border"
        horizontal={!horizontal}
        vertical={horizontal}
      />
      {horizontal ? (
        <>
          <XAxis
            type="number"
            tick={{ fontSize: 11 }}
            tickFormatter={compactTick}
          />
          <YAxis
            type="category"
            dataKey={xKey}
            width={categoryWidth}
            interval={0}
            tickLine={false}
            axisLine={false}
            tick={(props: {
              x?: string | number
              y?: string | number
              payload?: { value?: unknown }
            }) => (
              <TruncatedTick
                x={props.x}
                y={props.y}
                payload={props.payload}
                side="left"
                maxChars={categoryMaxChars}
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
          maxBarSize={horizontal ? 28 : 64}
          isAnimationActive={animate}
        />
      ))}
    </BarChart>
  )
}
