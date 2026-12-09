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
import { useAdminFeedback } from "@/features/admin/hooks/use-admin-feedback"
import { FEEDBACK_REASON_OPTIONS } from "@/features/feedback/types"

function formatWhen(iso: string) {
  const date = new Date(iso)
  if (Number.isNaN(date.getTime())) return "—"
  return date.toLocaleString(undefined, {
    year: "numeric",
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  })
}

function reasonLabel(reason: string) {
  return (
    FEEDBACK_REASON_OPTIONS.find((option) => option.value === reason)?.label ??
    reason
  )
}

function truncate(text: string | null | undefined, max = 80) {
  const value = (text || "").trim()
  if (!value) return "—"
  if (value.length <= max) return value
  return `${value.slice(0, max - 1)}…`
}

export function AdminFeedbackTable() {
  const { data, isLoading, isError, error } = useAdminFeedback()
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
        {error instanceof Error ? error.message : "Failed to load feedback"}
      </p>
    )
  }

  return (
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead>When</TableHead>
          <TableHead>User</TableHead>
          <TableHead>Reason</TableHead>
          <TableHead>Comment</TableHead>
          <TableHead>Answer</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {items.length === 0 ? (
          <TableRow>
            <TableCell
              colSpan={5}
              className="h-24 text-center text-muted-foreground"
            >
              No feedback yet
            </TableCell>
          </TableRow>
        ) : (
          items.map((row) => (
            <TableRow key={row.id}>
              <TableCell className="whitespace-nowrap text-xs">
                {formatWhen(row.created_at)}
              </TableCell>
              <TableCell>
                <div className="font-medium">{row.user_name ?? "—"}</div>
                <div className="text-xs text-muted-foreground">
                  {row.user_email}
                </div>
              </TableCell>
              <TableCell>
                <div className="text-sm">{reasonLabel(row.reason)}</div>
                {row.reason_text ? (
                  <div className="text-xs text-muted-foreground">
                    {truncate(row.reason_text, 60)}
                  </div>
                ) : null}
              </TableCell>
              <TableCell className="max-w-48 text-xs">
                {truncate(row.comment, 70)}
              </TableCell>
              <TableCell className="max-w-[16rem] text-xs text-muted-foreground">
                {truncate(row.answer_snapshot, 90)}
              </TableCell>
            </TableRow>
          ))
        )}
      </TableBody>
    </Table>
  )
}
