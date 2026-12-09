"use client"

import Link from "next/link"

import { Badge } from "@/components/ui/badge"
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
import {
  feedbackReasonLabel,
  feedbackStatusLabel,
  feedbackStatusVariant,
  formatFeedbackWhen,
  truncateFeedbackText,
} from "@/features/admin/lib/feedback-labels"
import type { FeedbackStatus } from "@/features/feedback/types"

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
          <TableHead>Status</TableHead>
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
            <TableRow key={row.id} className="cursor-pointer hover:bg-muted/40">
              <TableCell className="whitespace-nowrap text-xs">
                <Link
                  href={`/admin/feedback/${row.id}`}
                  className="block min-h-10 py-1"
                >
                  {formatFeedbackWhen(row.created_at)}
                </Link>
              </TableCell>
              <TableCell>
                <Link
                  href={`/admin/feedback/${row.id}`}
                  className="block min-h-10 py-1"
                >
                  <div className="font-medium">{row.user_name ?? "—"}</div>
                  <div className="text-xs text-muted-foreground">
                    {row.user_email}
                  </div>
                </Link>
              </TableCell>
              <TableCell>
                <Link
                  href={`/admin/feedback/${row.id}`}
                  className="block min-h-10 py-1"
                >
                  <div className="text-sm">
                    {feedbackReasonLabel(row.reason)}
                  </div>
                  {row.reason_text ? (
                    <div className="text-xs text-muted-foreground">
                      {truncateFeedbackText(row.reason_text, 60)}
                    </div>
                  ) : null}
                </Link>
              </TableCell>
              <TableCell className="max-w-48 text-xs">
                <Link
                  href={`/admin/feedback/${row.id}`}
                  className="block min-h-10 py-1"
                >
                  {truncateFeedbackText(row.comment, 70)}
                </Link>
              </TableCell>
              <TableCell>
                <Link
                  href={`/admin/feedback/${row.id}`}
                  className="block min-h-10 py-1"
                >
                  <Badge
                    variant={feedbackStatusVariant(
                      row.status as FeedbackStatus
                    )}
                  >
                    {feedbackStatusLabel(row.status)}
                  </Badge>
                </Link>
              </TableCell>
            </TableRow>
          ))
        )}
      </TableBody>
    </Table>
  )
}
