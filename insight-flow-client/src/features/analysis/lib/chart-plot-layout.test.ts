import { describe, expect, it } from "vitest"

import {
  chartPlotHeight,
  chartPlotMinWidth,
  resolveChartPlotSize,
} from "@/features/analysis/lib/chart-plot-layout"

describe("chartPlotHeight", () => {
  it("keeps pie square-sized", () => {
    expect(chartPlotHeight("pie", 5, false)).toBe(288)
    expect(chartPlotHeight("pie", 5, true)).toBe(256)
  })

  it("grows horizontal bars with row count but caps", () => {
    const short = chartPlotHeight("horizontal_bar", 3, false)
    const tall = chartPlotHeight("horizontal_bar", 12, false)
    expect(tall).toBeGreaterThan(short)
    expect(tall).toBeLessThanOrEqual(400)
  })
})

describe("resolveChartPlotSize", () => {
  it("fills desktop container width", () => {
    const size = resolveChartPlotSize(
      { type: "bar", data: [{ a: 1 }, { a: 2 }] },
      900,
      false,
      900
    )
    expect(size.width).toBe(900)
    expect(size.shellMaxHeight).toBeNull()
    expect(size.center).toBe(false)
  })

  it("uses min width on mobile so the shell can scroll", () => {
    const minW = chartPlotMinWidth("bar", 5)
    const size = resolveChartPlotSize(
      { type: "bar", data: [{ a: 1 }, { a: 2 }] },
      320,
      true,
      800
    )
    expect(size.width).toBe(minW)
    expect(size.width).toBeGreaterThan(320)
    expect(size.shellMaxHeight).toBe(Math.round(800 * 0.55))
  })

  it("centers a square pie within the container", () => {
    const size = resolveChartPlotSize(
      { type: "pie", data: [{ n: "a", v: 1 }] },
      900,
      false,
      900
    )
    expect(size.width).toBe(size.height)
    expect(size.center).toBe(true)
    expect(size.width).toBeLessThan(900)
  })
})
