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

  if (chart.type === "table") {
    return <ChartDataTable chart={chart} />
  }

  return (
    <div className={cn("w-full", crowded ? "h-72" : "h-64", className)}>
      <ResponsiveContainer width="100%" height="100%">
        {renderChart(chart)}
      </ResponsiveContainer>
    </div>
  )
}
