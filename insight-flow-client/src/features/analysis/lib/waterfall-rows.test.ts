import { describe, expect, it } from "vitest"

import { buildWaterfallRows } from "@/features/analysis/lib/waterfall-rows"

describe("buildWaterfallRows", () => {
  it("marks explicit is_total and whole-label totals only", () => {
    const rows = buildWaterfallRows({
      type: "waterfall",
      x_key: "step",
      y_keys: ["delta"],
      data: [
        { step: "Start", delta: 100, is_total: true },
        { step: "Startup costs", delta: -20 },
        { step: "Open rate", delta: 5 },
        { step: "End", delta: 85, is_total: true },
      ],
    })
    expect(rows.map((row) => row.kind)).toEqual([
      "total",
      "decrease",
      "increase",
      "total",
    ])
  })

  it("does not treat a numeric total column as a marker", () => {
    const rows = buildWaterfallRows({
      type: "waterfall",
      x_key: "step",
      y_keys: ["delta"],
      data: [
        { step: "Revenue", delta: 100, total: 100 },
        { step: "Cost", delta: -40, total: 60 },
      ],
    })
    expect(rows.every((row) => row.kind !== "total")).toBe(true)
  })
})
