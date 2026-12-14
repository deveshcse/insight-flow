"use client"

import { ResponsiveContainer } from "recharts"

import {
  ChartDataTable,
  renderChart,
} from "@/features/analysis/components/analysis-chart-render"
import type { ChartSpec } from "@/features/analysis/types"
import { cn } from "@/lib/utils"

function plotSizeClass(chart: ChartSpec) {
  const pointCount = chart.data?.length || 0
  const crowded = pointCount > 6
  const many = pointCount > 8

  if (chart.type === "pie") {
    return "aspect-square h-64 w-64 md:h-72 md:w-72"
  }
  if (chart.type === "horizontal_bar") {
    // Height scales with rows; width stays wide enough for category labels.
    if (many) return "h-[22rem] min-w-[36rem] md:h-80 md:min-w-0"
    if (crowded) return "h-72 min-w-[34rem] md:h-72 md:min-w-0"
    return "h-64 min-w-[32rem] md:h-64 md:min-w-0"
  }
  if (crowded) {
    return "h-64 min-w-[28rem] md:h-72 md:min-w-0 md:aspect-[16/9] md:max-h-80"
  }
  return "h-56 min-w-[26rem] md:h-64 md:min-w-0 md:aspect-[2/1] md:max-h-72"
}

/** Renders chart or table body (no card chrome / title). */
export function ChartBody({
  chart,
  className,
}: {
  chart: ChartSpec
  className?: string
}) {
  if (chart.type === "table") {
    return <ChartDataTable chart={chart} />
  }

  const plotClass = plotSizeClass(chart)
  const isPie = chart.type === "pie"

  return (
    <div
      className={cn(
        // Mobile: scroll X+Y inside a viewport-capped frame.
        // Desktop: natural size, no forced min-width.
        "w-full overflow-auto overscroll-contain",
        "max-h-[55vh] touch-pan-x touch-pan-y md:max-h-none",
        isPie && "flex justify-center md:block",
        className
      )}
    >
      <div className={cn("relative", plotClass)}>
        <ResponsiveContainer width="100%" height="100%">
          {renderChart(chart)}
        </ResponsiveContainer>
      </div>
    </div>
  )
}
