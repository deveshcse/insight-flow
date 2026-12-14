"use client"

import { ResponsiveContainer } from "recharts"

import {
  ChartDataTable,
  renderChart,
} from "@/features/analysis/components/analysis-chart-render"
import type { ChartSpec } from "@/features/analysis/types"
import { cn } from "@/lib/utils"

/** Renders chart or table body (no card chrome / title). */
export function ChartBody({
  chart,
  className,
}: {
  chart: ChartSpec
  className?: string
}) {
  const pointCount = chart.data?.length || 0
  const crowded = pointCount > 6
  const horizontal = chart.type === "horizontal_bar"

  if (chart.type === "table") {
    return <ChartDataTable chart={chart} />
  }

  // Wide chat column: prefer aspect height so bars/lines don’t look flat.
  // Pie stays nearer square so the plot doesn’t float in a wide strip.
  const heightClass =
    chart.type === "pie"
      ? "aspect-square max-h-80 w-full max-w-sm mx-auto"
      : horizontal
        ? pointCount > 8
          ? "h-[28rem] md:h-[32rem]"
          : crowded
            ? "h-96 md:h-[28rem]"
            : "h-80 md:h-96"
        : crowded
          ? "aspect-[16/9] min-h-72 max-h-[28rem]"
          : "aspect-[2/1] min-h-64 max-h-96"

  return (
    <div className={cn("w-full", heightClass, className)}>
      <ResponsiveContainer width="100%" height="100%">
        {renderChart(chart)}
      </ResponsiveContainer>
    </div>
  )
}
