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
import { useAdminUsageRuns } from "@/features/admin/hooks/use-admin-usage"
import {
  askPathLabel,
  formatCount,
  formatUsd,
  formatUsageWhen,
} from "@/features/admin/lib/usage-format"

export function AdminUsageRunsTable() {
  const { data, isLoading, isError, error } = useAdminUsageRuns()
  const items = data?.items ?? []

  if (isLoading) {
    return (
      <div className="space-y-2 p-4">
        {Array.from({ length: 5 }).map((_, index) => (
          <Skeleton key={index} className="h-10 w-full" />
        ))}
      </div>
    )
  }

  if (isError) {
    return (
      <p className="p-4 text-sm text-destructive">
        {error instanceof Error ? error.message : "Failed to load ask usage"}
      </p>
    )
  }

  return (
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead>When</TableHead>
          <TableHead>User</TableHead>
          <TableHead>Path</TableHead>
          <TableHead>Model</TableHead>
          <TableHead className="text-right">Calls</TableHead>
          <TableHead className="text-right">Tokens</TableHead>
          <TableHead className="text-right">Server $</TableHead>
          <TableHead className="text-right">BYOK $</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {items.length === 0 ? (
          <TableRow>
            <TableCell
              colSpan={8}
              className="h-24 text-center text-muted-foreground"
            >
              No per-question rows yet
            </TableCell>
          </TableRow>
        ) : (
          items.map((row) => (
            <TableRow key={row.id}>
              <TableCell className="whitespace-nowrap text-xs">
                {formatUsageWhen(row.created_at)}
              </TableCell>
              <TableCell>
                <div className="font-medium">{row.user_name ?? "—"}</div>
                <div className="text-xs text-muted-foreground">
                  {row.user_email}
                </div>
              </TableCell>
              <TableCell className="text-xs">
                {askPathLabel(row.ask_path)}
              </TableCell>
              <TableCell>
                <div className="max-w-40 truncate text-sm">
                  {row.primary_model ?? "—"}
                </div>
                <div className="text-xs text-muted-foreground">
                  {row.primary_provider ?? ""}
                </div>
              </TableCell>
              <TableCell className="text-right text-xs">
                {row.chat_call_count}c / {row.embed_call_count}e
              </TableCell>
              <TableCell className="text-right text-xs">
                {formatCount(row.total_tokens)}
              </TableCell>
              <TableCell className="text-right">
                {formatUsd(row.server_cost_usd)}
              </TableCell>
              <TableCell className="text-right">
                {formatUsd(row.byok_cost_usd)}
              </TableCell>
            </TableRow>
          ))
        )}
      </TableBody>
    </Table>
  )
}
