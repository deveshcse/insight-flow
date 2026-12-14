import { describe, expect, it } from "vitest"

import {
  chartsFromMeta,
  nextQuestionFromMeta,
  parseCharts,
} from "@/features/analysis/lib/chart-spec"

describe("parseCharts", () => {
  it("keeps valid chart types and drops unknown ones", () => {
    const charts = parseCharts([
      {
        type: "BAR",
        title: "Revenue",
        x_key: "month",
        y_keys: ["total"],
        data: [{ month: "Jan", total: 10 }],
      },
      { type: "radar", data: [] },
      null,
    ])

    expect(charts).toHaveLength(1)
    expect(charts[0]).toMatchObject({
      type: "bar",
      title: "Revenue",
      x_key: "month",
      y_keys: ["total"],
    })
    expect(charts[0].id).toBe("legacy:0:bar:Revenue")
  })

  it("preserves an existing chart id", () => {
    const [chart] = parseCharts([
      {
        id: "chart-abc",
        type: "bar",
        title: "Revenue",
        data: [{ month: "Jan", total: 10 }],
      },
    ])
    expect(chart.id).toBe("chart-abc")
  })

  it("accepts camelCase aliases and caps rows at 50", () => {
    const rows = Array.from({ length: 60 }, (_, index) => ({
      name: `n${index}`,
      value: index,
    }))
    const [chart] = parseCharts([
      {
        type: "pie",
        nameKey: "name",
        valueKey: "value",
        yKeys: ["value"],
        data: rows,
      },
    ])

    expect(chart.name_key).toBe("name")
    expect(chart.value_key).toBe("value")
    expect(chart.y_keys).toEqual(["value"])
    expect(chart.data).toHaveLength(50)
  })

  it("returns empty for non-array input", () => {
    expect(parseCharts(undefined)).toEqual([])
    expect(parseCharts({ type: "bar" })).toEqual([])
  })

  it("accepts new chart types and series_colors", () => {
    const [chart] = parseCharts([
      {
        type: "horizontal_bar",
        x_key: "name",
        y_keys: ["sales"],
        series_colors: { sales: "positive" },
        data: [{ name: "A", sales: 1 }],
      },
    ])
    expect(chart.type).toBe("horizontal_bar")
    expect(chart.series_colors).toEqual({ sales: "positive" })
    expect(
      parseCharts([{ type: "waterfall", data: [{ step: "A", delta: 1 }] }])[0]
        .type
    ).toBe("waterfall")
    expect(
      parseCharts([{ type: "scatter", data: [{ x: 1, y: 2 }] }])[0].type
    ).toBe("scatter")
  })
})

describe("chartsFromMeta / nextQuestionFromMeta", () => {
  it("reads charts from message meta", () => {
    expect(
      chartsFromMeta({
        charts: [{ type: "line", x_key: "t", y_keys: ["v"], data: [] }],
      })
    ).toHaveLength(1)
    expect(chartsFromMeta(null)).toEqual([])
  })

  it("normalizes next_question and falls back label from question", () => {
    expect(
      nextQuestionFromMeta({
        next_question: { question: "  What next?  " },
      })
    ).toEqual({ label: "What next?", question: "What next?" })
    expect(nextQuestionFromMeta({ next_question: { question: "" } })).toBeNull()
  })
})
