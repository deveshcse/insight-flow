import { describe, expect, it } from "vitest"

import {
  resolveChartColor,
  isChartColorToken,
} from "@/features/analysis/lib/resolve-chart-color"

describe("resolveChartColor", () => {
  it("maps allowlisted tokens to CSS vars", () => {
    expect(isChartColorToken("positive")).toBe(true)
    expect(isChartColorToken("bg-red-500")).toBe(false)
    expect(resolveChartColor({ sales: "positive" }, "sales", 0)).toBe(
      "var(--chart-positive)"
    )
  })

  it("falls back to categorical chart-N", () => {
    expect(resolveChartColor({}, "missing", 0)).toBe("var(--chart-1)")
    expect(resolveChartColor({ x: "#fff" }, "x", 2)).toBe("var(--chart-3)")
  })
})
