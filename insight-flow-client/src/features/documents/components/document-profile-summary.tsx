"use client"

import type { DocumentProfile } from "@/features/documents/types"

type DocumentProfileSummaryProps = {
  profile: DocumentProfile
}

export function DocumentProfileSummary({ profile }: DocumentProfileSummaryProps) {
  return (
    <div className="mt-2 space-y-2 rounded-md bg-muted/60 px-2 py-2 text-xs text-muted-foreground">
      <p>
        {profile.row_count.toLocaleString()} rows ·{" "}
        {profile.column_count.toLocaleString()} columns
        {profile.duplicate_row_count > 0
          ? ` · ${profile.duplicate_row_count.toLocaleString()} duplicate rows`
          : ""}
      </p>
      <ul className="space-y-1">
        {profile.columns.slice(0, 8).map((column) => (
          <li key={column.name} className="flex items-baseline justify-between gap-2">
            <span className="truncate font-medium text-foreground">{column.name}</span>
            <span className="shrink-0 tabular-nums">
              {column.dtype}
              {column.null_count > 0 ? ` · ${column.null_pct}% null` : ""}
            </span>
          </li>
        ))}
        {profile.columns.length > 8 ? (
          <li>+{profile.columns.length - 8} more columns</li>
        ) : null}
      </ul>
    </div>
  )
}
