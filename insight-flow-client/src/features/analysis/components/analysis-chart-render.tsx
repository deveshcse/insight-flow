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
  Tooltip,
  XAxis,
  YAxis,
} from "recharts"

import {
  ChartTooltip,
  cartesianMargin,
  formatChartCell,
  xAxisProps,
} from "@/features/analysis/components/analysis-chart-axis"
import type { ChartSpec } from "@/features/analysis/types"

const COLORS = [
  "var(--chart-1, #2563eb)",
  "var(--chart-2, #16a34a)",
  "var(--chart-3, #ea580c)",
  "var(--chart-4, #9333ea)",
  "var(--chart-5, #0891b2)",
]

export function renderChart(
  chart: ChartSpec,
  options?: { animate?: boolean }
) {
  const animate = options?.animate !== false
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
          isAnimationActive={animate}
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
            isAnimationActive={animate}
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
            isAnimationActive={animate}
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
          isAnimationActive={animate}
        />
      ))}
    </BarChart>
  )
}

export function ChartDataTable({ chart }: { chart: ChartSpec }) {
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
              <th
                key={column}
                className="px-2 py-1.5 font-medium text-muted-foreground"
              >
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
                  {formatChartCell(row[column])}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
