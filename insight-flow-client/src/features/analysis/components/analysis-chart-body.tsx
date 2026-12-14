"use client"

import { useRef } from "react"
import { ResponsiveContainer } from "recharts"

import {
  ChartDataTable,
  renderChart,
} from "@/features/analysis/components/analysis-chart-render"
import { useChartPlotSize } from "@/features/analysis/hooks/use-chart-plot-size"
import { chartPlotMinWidth } from "@/features/analysis/lib/chart-plot-layout"
import type { ChartSpec } from "@/features/analysis/types"
import { useIsMobile } from "@/hooks/use-mobile"
import { cn } from "@/lib/utils"

/** Renders chart or table body (no card chrome / title). */
export function ChartBody({
  chart,
  className,
}: {
  chart: ChartSpec
  className?: string
}) {
  const shellRef = useRef<HTMLDivElement>(null)
  const isMobile = useIsMobile()
  const plot = useChartPlotSize(chart, shellRef)

  if (chart.type === "table") {
    return <ChartDataTable chart={chart} />
  }

  const pointCount = chart.data?.length ?? 0
  const preMeasureMinWidth =
    isMobile && !plot.center
      ? chartPlotMinWidth(chart.type, pointCount)
      : undefined

  return (
    <div
      ref={shellRef}
      className={cn(
        "w-full overscroll-contain touch-pan-x touch-pan-y",
        "overflow-auto",
        plot.center && "flex justify-center",
        className
      )}
      style={
        plot.shellMaxHeight != null
          ? { maxHeight: plot.shellMaxHeight }
          : undefined
      }
    >
      <div
        className="relative shrink-0"
        style={{
          width: plot.width > 0 ? plot.width : "100%",
          height: plot.height,
          minWidth: plot.width > 0 ? undefined : preMeasureMinWidth,
        }}
      >
        <ResponsiveContainer width="100%" height="100%">
          {renderChart(chart)}
        </ResponsiveContainer>
      </div>
    </div>
  )
}
