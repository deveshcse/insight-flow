"use client"

import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts"

import type { ChartSpec } from "@/features/analysis/types"
import { cn } from "@/lib/utils"

const COLORS = [
  "var(--chart-1, #2563eb)",
  "var(--chart-2, #16a34a)",
  "var(--chart-3, #ea580c)",
  "var(--chart-4, #9333ea)",
  "var(--chart-5, #0891b2)",
]

type AnalysisVisualsProps = {
  charts?: ChartSpec[]
  className?: string
}

export function AnalysisVisuals({ charts = [], className }: AnalysisVisualsProps) {
  if (!charts.length) return null

  return (
    <div className={cn("flex flex-col gap-4", className)}>
      {charts.map((chart, index) => (
        <ChartCard key={`${chart.type}-${chart.title || index}`} chart={chart} />
      ))}
    </div>
  )
}

function ChartCard({ chart }: { chart: ChartSpec }) {
  const pointCount = chart.data?.length || 0
  const crowded = pointCount > 6

  return (
    <div className="rounded-xl border border-border/70 bg-background p-3">
      {chart.title ? (
        <p className="mb-3 text-sm font-medium text-foreground">{chart.title}</p>
      ) : null}
      {chart.type === "table" ? (
        <DataTable chart={chart} />
      ) : (
        <div className={cn("w-full", crowded ? "h-72" : "h-64")}>
          <ResponsiveContainer width="100%" height="100%">
            {renderChart(chart)}
          </ResponsiveContainer>
        </div>
      )}
    </div>
  )
}

function trimLabel(value: unknown, maxChars: number) {
  const full = String(value ?? "")
  if (full.length <= maxChars) return full
  return `${full.slice(0, Math.max(1, maxChars - 1))}…`
}

/** Trimmed axis label; full name available via native tooltip on hover. */
function TruncatedTick({
  x = 0,
  y = 0,
  payload,
  angled = false,
  maxChars = 12,
}: {
  x?: string | number
  y?: string | number
  payload?: { value?: unknown }
  angled?: boolean
  maxChars?: number
}) {
  const full = String(payload?.value ?? "")
  const label = trimLabel(full, maxChars)
  const tx = typeof x === "number" ? x : Number(x) || 0
  const ty = typeof y === "number" ? y : Number(y) || 0

  return (
    <g transform={`translate(${tx},${ty})`}>
      <title>{full}</title>
      <text
        dy={angled ? 4 : 12}
        dx={angled ? -2 : 0}
        textAnchor={angled ? "end" : "middle"}
        transform={angled ? "rotate(-35)" : undefined}
        fontSize={11}
        className="fill-muted-foreground"
        style={{ cursor: full.length > maxChars ? "help" : "default" }}
      >
        {label}
      </text>
    </g>
  )
}

function ChartTooltip({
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
              {formatCell(entry.value)}
            </span>
          </div>
        ))}
      </div>
    </div>
  )
}

function categoryCount(data: ChartSpec["data"]) {
  return data?.length || 0
}

function xAxisProps(data: ChartSpec["data"], xKey: string) {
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

function cartesianMargin(data: ChartSpec["data"]) {
  const crowded = categoryCount(data) > 6
  return {
    top: 8,
    right: 12,
    left: 4,
    bottom: crowded ? 8 : 4,
  }
}

function renderChart(chart: ChartSpec) {
  const data = chart.data
  const xKey = chart.x_key || Object.keys(data[0] || {})[0] || "name"
  const yKeys =
    chart.y_keys && chart.y_keys.length > 0
      ? chart.y_keys
      : Object.keys(data[0] || {}).filter((key) => key !== xKey).slice(0, 3)
  const axis = xAxisProps(data, xKey)
  const margin = cartesianMargin(data)

  if (chart.type === "pie") {
    const nameKey = chart.name_key || xKey
    const valueKey = chart.value_key || yKeys[0] || "value"
    return (
      <PieChart>
        <Pie
          data={data}
          dataKey={valueKey}
          nameKey={nameKey}
          cx="50%"
          cy="50%"
          outerRadius={90}
          label
        >
          {data.map((_, index) => (
            <Cell key={index} fill={COLORS[index % COLORS.length]} />
          ))}
        </Pie>
        <Tooltip content={<ChartTooltip />} />
        <Legend />
      </PieChart>
    )
  }

  if (chart.type === "line") {
    return (
      <LineChart data={data} margin={margin}>
        <CartesianGrid strokeDasharray="3 3" className="stroke-border" />
        <XAxis {...axis} />
        <YAxis tick={{ fontSize: 12 }} width={48} />
        <Tooltip content={<ChartTooltip />} />
        <Legend />
        {yKeys.map((key, index) => (
          <Line
            key={key}
            type="monotone"
            dataKey={key}
            stroke={COLORS[index % COLORS.length]}
            strokeWidth={2}
            dot={false}
          />
        ))}
      </LineChart>
    )
  }

  if (chart.type === "area") {
    return (
      <AreaChart data={data} margin={margin}>
        <CartesianGrid strokeDasharray="3 3" className="stroke-border" />
        <XAxis {...axis} />
        <YAxis tick={{ fontSize: 12 }} width={48} />
        <Tooltip content={<ChartTooltip />} />
        <Legend />
        {yKeys.map((key, index) => (
          <Area
            key={key}
            type="monotone"
            dataKey={key}
            stroke={COLORS[index % COLORS.length]}
            fill={COLORS[index % COLORS.length]}
            fillOpacity={0.25}
          />
        ))}
      </AreaChart>
    )
  }

  return (
    <BarChart data={data} margin={margin} barCategoryGap="18%">
      <CartesianGrid strokeDasharray="3 3" className="stroke-border" />
      <XAxis {...axis} />
      <YAxis tick={{ fontSize: 12 }} width={48} />
      <Tooltip content={<ChartTooltip />} />
      <Legend />
      {yKeys.map((key, index) => (
        <Bar
          key={key}
          dataKey={key}
          fill={COLORS[index % COLORS.length]}
          radius={[4, 4, 0, 0]}
          maxBarSize={48}
        />
      ))}
    </BarChart>
  )
}

function DataTable({ chart }: { chart: ChartSpec }) {
  const rows = chart.data
  if (!rows.length) {
    return <p className="text-sm text-muted-foreground">No rows to display.</p>
  }
  const columns =
    chart.y_keys && chart.y_keys.length
      ? [chart.x_key, ...chart.y_keys].filter(Boolean).map(String)
      : Object.keys(rows[0])

  return (
    <div className="overflow-x-auto">
      <table className="w-full min-w-[320px] border-collapse text-left text-sm">
        <thead>
          <tr className="border-b border-border">
            {columns.map((column) => (
              <th key={column} className="px-2 py-1.5 font-medium text-muted-foreground">
                {column}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, index) => (
            <tr key={index} className="border-b border-border/60">
              {columns.map((column) => (
                <td key={column} className="px-2 py-1.5 text-foreground">
                  {formatCell(row[column])}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

function formatCell(value: unknown) {
  if (value == null) return "—"
  if (typeof value === "number") return Number.isInteger(value) ? String(value) : value.toFixed(2)
  return String(value)
}
