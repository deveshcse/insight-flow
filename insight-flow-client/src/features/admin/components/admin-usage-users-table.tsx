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
import { useAdminUsageUsers } from "@/features/admin/hooks/use-admin-usage"
import {
  formatCount,
  formatUsd,
  formatUsageWhen,
} from "@/features/admin/lib/usage-format"

export function AdminUsageUsersTable() {
  const { data, isLoading, isError, error } = useAdminUsageUsers()
  const items = data?.items ?? []

  if (isLoading) {
    return (
      <div className="space-y-2 p-4">
        {Array.from({ length: 4 }).map((_, index) => (
          <Skeleton key={index} className="h-10 w-full" />
        ))}
      </div>
    )
  }

  if (isError) {
    return (
      <p className="p-4 text-sm text-destructive">
        {error instanceof Error ? error.message : "Failed to load user usage"}
      </p>
    )
  }

  return (
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead>User</TableHead>
          <TableHead className="text-right">Asks</TableHead>
          <TableHead className="text-right">Server $</TableHead>
          <TableHead className="text-right">Avg / ask</TableHead>
          <TableHead className="text-right">BYOK $</TableHead>
          <TableHead>Last ask</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {items.length === 0 ? (
          <TableRow>
            <TableCell
              colSpan={6}
              className="h-24 text-center text-muted-foreground"
            >
              No usage yet — ask a question in the app first
            </TableCell>
          </TableRow>
        ) : (
          items.map((row) => (
            <TableRow key={row.user_id}>
              <TableCell>
                <div className="font-medium">{row.name ?? "—"}</div>
                <div className="text-xs text-muted-foreground">{row.email}</div>
              </TableCell>
              <TableCell className="text-right">
                {formatCount(row.ask_count)}
              </TableCell>
              <TableCell className="text-right">
                {formatUsd(row.server_cost_usd)}
              </TableCell>
              <TableCell className="text-right">
                {formatUsd(row.avg_server_cost_usd)}
              </TableCell>
              <TableCell className="text-right">
                {formatUsd(row.byok_cost_usd)}
              </TableCell>
              <TableCell className="whitespace-nowrap text-xs">
                {formatUsageWhen(row.last_ask_at)}
              </TableCell>
            </TableRow>
          ))
        )}
      </TableBody>
    </Table>
  )
}
