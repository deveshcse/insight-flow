import type { ChartSpec } from "@/features/analysis/types"

export type WaterfallRow = {
  label: string
  base: number
  rise: number
  fall: number
  total: number
  kind: "increase" | "decrease" | "total"
}

function asNumber(value: unknown): number | null {
  if (typeof value === "number" && Number.isFinite(value)) return value
  if (typeof value === "string" && value.trim() && !Number.isNaN(Number(value))) {
    return Number(value)
  }
  return null
}

/** Expand chart rows into stacked invisible-base + rise/fall segments. */
export function buildWaterfallRows(chart: ChartSpec): WaterfallRow[] {
  const xKey = chart.x_key || Object.keys(chart.data[0] || {})[0] || "name"
  const deltaKey =
    chart.y_keys?.find((key) => /delta|change|value/i.test(key)) ||
    chart.y_keys?.[0] ||
    "delta"

  const out: WaterfallRow[] = []
  let running = 0

  for (const row of chart.data) {
    const label = String(row[xKey] ?? "")
    const explicitBase = asNumber(row.base)
    const delta =
      asNumber(row[deltaKey]) ??
      asNumber(row.delta) ??
      asNumber(row.value) ??
      0
    const isTotal =
      Boolean(row.is_total) ||
      Boolean(row.total) ||
      /total|sum|end|start|open|close/i.test(label)

    if (isTotal && explicitBase == null) {
      const totalValue = asNumber(row[deltaKey]) ?? running
      out.push({
        label,
        base: 0,
        rise: totalValue > 0 ? totalValue : 0,
        fall: totalValue < 0 ? Math.abs(totalValue) : 0,
        total: totalValue,
        kind: "total",
      })
      running = totalValue
      continue
    }

    const base = explicitBase ?? Math.min(running, running + delta)
    if (delta >= 0) {
      out.push({
        label,
        base,
        rise: delta,
        fall: 0,
        total: running + delta,
        kind: isTotal ? "total" : "increase",
      })
    } else {
      out.push({
        label,
        base: explicitBase ?? running + delta,
        rise: 0,
        fall: Math.abs(delta),
        total: running + delta,
        kind: isTotal ? "total" : "decrease",
      })
    }
    running += delta
  }

  return out
}
