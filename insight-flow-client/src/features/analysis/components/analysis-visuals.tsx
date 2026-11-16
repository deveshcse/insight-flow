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
  return (
    <div className="rounded-xl border border-border/70 bg-background p-3">
      {chart.title ? (
        <p className="mb-3 text-sm font-medium text-foreground">{chart.title}</p>
      ) : null}
      {chart.type === "table" ? (
        <DataTable chart={chart} />
      ) : (
        <div className="h-64 w-full">
          <ResponsiveContainer width="100%" height="100%">
            {renderChart(chart)}
          </ResponsiveContainer>
        </div>
      )}
    </div>
  )
}

function renderChart(chart: ChartSpec) {
  const data = chart.data
  const xKey = chart.x_key || Object.keys(data[0] || {})[0] || "name"
  const yKeys =
    chart.y_keys && chart.y_keys.length > 0
      ? chart.y_keys
      : Object.keys(data[0] || {}).filter((key) => key !== xKey).slice(0, 3)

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
        <Tooltip />
        <Legend />
      </PieChart>
    )
  }

  if (chart.type === "line") {
    return (
      <LineChart data={data}>
        <CartesianGrid strokeDasharray="3 3" className="stroke-border" />
        <XAxis dataKey={xKey} tick={{ fontSize: 12 }} />
        <YAxis tick={{ fontSize: 12 }} />
        <Tooltip />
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
      <AreaChart data={data}>
        <CartesianGrid strokeDasharray="3 3" className="stroke-border" />
        <XAxis dataKey={xKey} tick={{ fontSize: 12 }} />
        <YAxis tick={{ fontSize: 12 }} />
        <Tooltip />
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
    <BarChart data={data}>
      <CartesianGrid strokeDasharray="3 3" className="stroke-border" />
      <XAxis dataKey={xKey} tick={{ fontSize: 12 }} />
      <YAxis tick={{ fontSize: 12 }} />
      <Tooltip />
      <Legend />
      {yKeys.map((key, index) => (
        <Bar
          key={key}
          dataKey={key}
          fill={COLORS[index % COLORS.length]}
          radius={[4, 4, 0, 0]}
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
