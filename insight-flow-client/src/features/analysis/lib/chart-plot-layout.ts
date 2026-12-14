import type { ChartSpec, ChartType } from "@/features/analysis/types"

export type ChartPlotSize = {
  /** Plot width in px (0 = use 100% until measured). */
  width: number
  height: number
  /** Cap the scroll shell on small viewports; null = uncapped. */
  shellMaxHeight: number | null
  center: boolean
}

/** Single height scale — no aspect-ratio, no competing Tailwind size classes. */
export function chartPlotHeight(
  type: ChartType,
  pointCount: number,
  isMobile: boolean
): number {
  if (type === "pie") return isMobile ? 256 : 288
  if (type === "horizontal_bar") {
    const row = isMobile ? 28 : 32
    return Math.min(400, Math.max(220, 56 + pointCount * row))
  }
  if (pointCount > 8) return isMobile ? 260 : 300
  if (pointCount > 6) return isMobile ? 248 : 288
  return isMobile ? 224 : 256
}

/**
 * Minimum plot width on narrow viewports so labels stay readable and
 * the shell scrolls instead of crushing the chart.
 */
export function chartPlotMinWidth(type: ChartType, pointCount: number): number {
  if (type === "pie") return 0
  if (type === "horizontal_bar") return pointCount > 8 ? 560 : 520
  return pointCount > 6 ? 440 : 400
}

export function resolveChartPlotSize(
  chart: Pick<ChartSpec, "type" | "data">,
  containerWidth: number,
  isMobile: boolean,
  viewportHeight: number
): ChartPlotSize {
  const pointCount = chart.data?.length ?? 0
  const height = chartPlotHeight(chart.type, pointCount, isMobile)
  const shellMaxHeight = isMobile
    ? Math.round(viewportHeight * 0.55)
    : null

  if (chart.type === "pie") {
    const side =
      containerWidth > 0 ? Math.min(height, containerWidth) : height
    return { width: side, height: side, shellMaxHeight, center: true }
  }

  const minWidth = chartPlotMinWidth(chart.type, pointCount)
  if (containerWidth <= 0) {
    // Pre-measure: fill shell; mobile min-width applied via CSS fallback.
    return { width: 0, height, shellMaxHeight, center: false }
  }

  const width = isMobile
    ? Math.max(containerWidth, minWidth)
    : containerWidth

  return { width, height, shellMaxHeight, center: false }
}
