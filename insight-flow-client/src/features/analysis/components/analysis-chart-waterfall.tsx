"use client"

import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts"

import {
  ChartTooltip,
  TruncatedTick,
  cartesianMargin,
} from "@/features/analysis/components/analysis-chart-axis"
import {
  isChartColorToken,
  resolveChartColor,
} from "@/features/analysis/lib/resolve-chart-color"
import { buildWaterfallRows } from "@/features/analysis/lib/waterfall-rows"
import type { ChartSpec } from "@/features/analysis/types"

function waterfallFill(
  chart: ChartSpec,
  kind: "increase" | "decrease" | "total",
  fallbackToken: "positive" | "negative" | "info"
) {
  const mapped = chart.series_colors?.[kind]
  if (isChartColorToken(mapped)) {
    return resolveChartColor(chart.series_colors, kind, 0)
  }
  return `var(--chart-${fallbackToken})`
}

export function renderWaterfallChart(
  chart: ChartSpec,
  options?: { animate?: boolean }
) {
  const animate = options?.animate !== false
  const rows = buildWaterfallRows(chart)
  const margin = cartesianMargin(rows.map((row) => ({ name: row.label })))
  const crowded = rows.length > 6
  const up = waterfallFill(chart, "increase", "positive")
  const down = waterfallFill(chart, "decrease", "negative")
  const totalFill = waterfallFill(chart, "total", "info")

  return (
    <BarChart data={rows} margin={margin} barCategoryGap="18%">
      <CartesianGrid strokeDasharray="3 3" className="stroke-border" />
      <XAxis
        dataKey="label"
        interval={0}
        height={crowded ? 56 : 30}
        tick={(props: {
          x?: string | number
          y?: string | number
          payload?: { value?: unknown }
        }) => (
          <TruncatedTick
            x={props.x}
            y={props.y}
            payload={props.payload}
            angled={crowded}
          />
        )}
      />
      <YAxis tick={{ fontSize: 12 }} width={48} />
      <Tooltip content={<ChartTooltip />} />
      <Legend />
      <Bar
        dataKey="base"
        stackId="waterfall"
        fill="transparent"
        isAnimationActive={false}
        legendType="none"
      />
      <Bar
        dataKey="rise"
        name="Increase"
        stackId="waterfall"
        radius={[4, 4, 0, 0]}
        isAnimationActive={animate}
      >
        {rows.map((row, index) => (
          <Cell
            key={`rise-${index}`}
            fill={row.kind === "total" ? totalFill : up}
          />
        ))}
      </Bar>
      <Bar
        dataKey="fall"
        name="Decrease"
        stackId="waterfall"
        radius={[4, 4, 0, 0]}
        isAnimationActive={animate}
      >
        {rows.map((row, index) => (
          <Cell
            key={`fall-${index}`}
            fill={row.kind === "total" ? totalFill : down}
          />
        ))}
      </Bar>
    </BarChart>
  )
}
