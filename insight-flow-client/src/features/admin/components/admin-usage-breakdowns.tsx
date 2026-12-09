"use client"

import { Skeleton } from "@/components/ui/skeleton"
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table"
import { useAdminUsageSummary } from "@/features/admin/hooks/use-admin-usage"
import {
  askPathLabel,
  formatCount,
  formatUsd,
} from "@/features/admin/lib/usage-format"

export function AdminUsageBreakdowns() {
  const { data, isLoading, isError } = useAdminUsageSummary()

  if (isLoading) {
    return (
      <div className="grid gap-4 lg:grid-cols-2">
        <Skeleton className="h-48 w-full" />
        <Skeleton className="h-48 w-full" />
      </div>
    )
  }

  if (isError || !data) {
    return null
  }

  return (
    <div className="grid gap-4 lg:grid-cols-2">
      <div className="overflow-hidden rounded-lg border bg-background">
        <div className="border-b px-3 py-2 text-sm font-medium">By ask path</div>
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Path</TableHead>
              <TableHead className="text-right">Asks</TableHead>
              <TableHead className="text-right">Server</TableHead>
              <TableHead className="text-right">Avg</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {data.by_ask_path.length === 0 ? (
              <TableRow>
                <TableCell
                  colSpan={4}
                  className="h-16 text-center text-muted-foreground"
                >
                  No asks yet
                </TableCell>
              </TableRow>
            ) : (
              data.by_ask_path.map((row) => (
                <TableRow key={row.ask_path}>
                  <TableCell>{askPathLabel(row.ask_path)}</TableCell>
                  <TableCell className="text-right">
                    {formatCount(row.ask_count)}
                  </TableCell>
                  <TableCell className="text-right">
                    {formatUsd(row.server_cost_usd)}
                  </TableCell>
                  <TableCell className="text-right">
                    {formatUsd(row.avg_server_cost_usd)}
                  </TableCell>
                </TableRow>
              ))
            )}
          </TableBody>
        </Table>
      </div>

      <div className="overflow-hidden rounded-lg border bg-background">
        <div className="border-b px-3 py-2 text-sm font-medium">
          By model (top calls)
        </div>
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Model</TableHead>
              <TableHead>Kind</TableHead>
              <TableHead className="text-right">Calls</TableHead>
              <TableHead className="text-right">Server $</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {data.by_model.length === 0 ? (
              <TableRow>
                <TableCell
                  colSpan={4}
                  className="h-16 text-center text-muted-foreground"
                >
                  No model calls yet
                </TableCell>
              </TableRow>
            ) : (
              data.by_model.map((row) => (
                <TableRow
                  key={`${row.provider}:${row.model}:${row.call_kind}`}
                >
                  <TableCell>
                    <div className="text-sm">{row.model}</div>
                    <div className="text-xs text-muted-foreground">
                      {row.provider}
                    </div>
                  </TableCell>
                  <TableCell className="text-xs">{row.call_kind}</TableCell>
                  <TableCell className="text-right">
                    {formatCount(row.call_count)}
                  </TableCell>
                  <TableCell className="text-right">
                    {formatUsd(row.server_cost_usd)}
                  </TableCell>
                </TableRow>
              ))
            )}
          </TableBody>
        </Table>
      </div>
    </div>
  )
}
