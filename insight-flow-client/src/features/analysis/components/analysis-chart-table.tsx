"use client"

import { formatChartCell } from "@/features/analysis/components/analysis-chart-axis"
import type { ChartSpec } from "@/features/analysis/types"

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
