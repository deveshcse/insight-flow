"use client"

import { ResponsiveContainer } from "recharts"

import {
  ChartDataTable,
  renderChart,
} from "@/features/analysis/components/analysis-chart-render"
import type { ChartSpec } from "@/features/analysis/types"

export const EXPORT_CHART_WIDTH_PX = 720
export const EXPORT_CHART_HEIGHT_PX = 320

type ExportChartFrameProps = {
  chart: ChartSpec
}

/** Fixed-size chart for PDF capture — avoids ResponsiveContainer 0×0. */
export function ExportChartFrame({ chart }: ExportChartFrameProps) {
  if (chart.type === "table") {
    return (
      <div
        style={{
          width: EXPORT_CHART_WIDTH_PX,
          minHeight: 120,
          background: "#ffffff",
          padding: 12,
          boxSizing: "border-box",
        }}
      >
        <ChartDataTable chart={chart} />
      </div>
    )
  }

  return (
    <div
      style={{
        width: EXPORT_CHART_WIDTH_PX,
        height: EXPORT_CHART_HEIGHT_PX,
        background: "#ffffff",
        boxSizing: "border-box",
      }}
    >
      <ResponsiveContainer
        width={EXPORT_CHART_WIDTH_PX}
        height={EXPORT_CHART_HEIGHT_PX}
        minWidth={0}
        minHeight={0}
        initialDimension={{
          width: EXPORT_CHART_WIDTH_PX,
          height: EXPORT_CHART_HEIGHT_PX,
        }}
      >
        {renderChart(chart, { animate: false })}
      </ResponsiveContainer>
    </div>
  )
}
