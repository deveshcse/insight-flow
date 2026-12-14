"use client"

import type { ChartSpec } from "@/features/analysis/types"

export function trimLabel(value: unknown, maxChars: number) {
  const full = String(value ?? "")
  if (full.length <= maxChars) return full
  return `${full.slice(0, Math.max(1, maxChars - 1))}…`
}

export function formatChartCell(value: unknown) {
  if (value == null) return "—"
  if (typeof value === "number") {
    return Number.isInteger(value) ? String(value) : value.toFixed(2)
  }
  return String(value)
}

export function TruncatedTick({
  x = 0,
  y = 0,
  payload,
  angled = false,
  /** Category Y-axis (horizontal bars): end-align left of the plot. */
  side = "bottom",
  maxChars = 12,
}: {
  x?: string | number
  y?: string | number
  payload?: { value?: unknown }
  angled?: boolean
  side?: "bottom" | "left"
  maxChars?: number
}) {
  const full = String(payload?.value ?? "")
  const label = trimLabel(full, maxChars)
  const tx = typeof x === "number" ? x : Number(x) || 0
  const ty = typeof y === "number" ? y : Number(y) || 0
  const isLeft = side === "left"

  return (
    <g transform={`translate(${tx},${ty})`}>
      <title>{full}</title>
      <text
        dy={isLeft ? 4 : angled ? 4 : 12}
        dx={isLeft ? -6 : angled ? -2 : 0}
        textAnchor={isLeft || angled ? "end" : "middle"}
        transform={angled && !isLeft ? "rotate(-35)" : undefined}
        fontSize={11}
        className="fill-muted-foreground"
        style={{ cursor: full.length > maxChars ? "help" : "default" }}
      >
        {label}
      </text>
    </g>
  )
}

/** Width reserved for horizontal-bar category labels (px). */
export function horizontalCategoryWidth(data: ChartSpec["data"], xKey: string) {
  const lengths = (data || []).map((row) => String(row[xKey] ?? "").length)
  const longest = lengths.length ? Math.max(...lengths) : 12
  // ~7.2px per char at 11px font; keep readable without eating the plot.
  const estimated = Math.ceil(Math.min(longest, 36) * 7.2) + 16
  return Math.min(280, Math.max(140, estimated))
}

export function horizontalCategoryMaxChars(labelWidth: number) {
  return Math.max(16, Math.min(36, Math.floor((labelWidth - 16) / 7.2)))
}

export function ChartTooltip({
  active,
  payload,
  label,
}: {
  active?: boolean
  payload?: Array<{ name?: string; value?: unknown; color?: string }>
  label?: unknown
}) {
  if (!active || !payload?.length) return null

  return (
    <div className="rounded-md border border-border bg-background px-2.5 py-2 text-xs shadow-md">
      <p className="mb-1.5 max-w-56 font-medium wrap-break-word text-foreground">
        {String(label ?? "")}
      </p>
      <div className="flex flex-col gap-1">
        {payload.map((entry, index) => (
          <div key={`${entry.name}-${index}`} className="flex items-center gap-2">
            <span
              className="size-2 shrink-0 rounded-full"
              style={{ background: entry.color }}
            />
            <span className="text-muted-foreground">{entry.name}</span>
            <span className="ms-auto font-medium text-foreground tabular-nums">
              {formatChartCell(entry.value)}
            </span>
          </div>
        ))}
      </div>
    </div>
  )
}

export function categoryCount(data: ChartSpec["data"]) {
  return data?.length || 0
}

export function xAxisProps(data: ChartSpec["data"], xKey: string) {
  const count = categoryCount(data)
  const crowded = count > 6
  const dense = count > 12
  const maxChars = dense ? 10 : crowded ? 12 : 18

  return {
    dataKey: xKey,
    interval: 0 as const,
    height: crowded ? 56 : 30,
    minTickGap: 0,
    tick: (props: {
      x?: string | number
      y?: string | number
      payload?: { value?: unknown }
    }) => (
      <TruncatedTick
        x={props.x}
        y={props.y}
        payload={props.payload}
        angled={crowded}
        maxChars={maxChars}
      />
    ),
  }
}

export function cartesianMargin(data: ChartSpec["data"]) {
  const crowded = categoryCount(data) > 6
  return {
    top: 12,
    right: 16,
    left: 8,
    // Room for angled category ticks under a wide plot.
    bottom: crowded ? 16 : 8,
  }
}
