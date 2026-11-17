"use client"

import type { Document } from "@/features/documents/types"

type DocumentProfileSummaryProps = {
  document: Document
}

export function DocumentProfileSummary({ document }: DocumentProfileSummaryProps) {
  const used = document.columns?.filter((column) => !column.is_ignored) ?? []
  const ignored = document.columns?.filter((column) => column.is_ignored) ?? []
  const configured = Boolean(document.columns_configured_at)

  return (
    <div className="mt-2 space-y-2 rounded-md bg-muted/60 px-2 py-2 text-xs text-muted-foreground">
      {!configured ? (
        <p>Column review required before analysis.</p>
      ) : (
        <>
          <p>
            {used.length} columns used
            {ignored.length > 0 ? ` · ${ignored.length} ignored` : ""}
            {document.profile
              ? ` · ${document.profile.row_count.toLocaleString()} rows`
              : ""}
          </p>
          <ul className="space-y-1">
            {used.slice(0, 8).map((column) => (
              <li
                key={`${column.position}-${column.original_name}`}
                className="flex items-baseline justify-between gap-2"
              >
                <span className="truncate font-medium text-foreground">
                  {column.display_name}
                </span>
                <span className="shrink-0 tabular-nums">
                  {column.role || column.dtype || ""}
                </span>
              </li>
            ))}
            {used.length > 8 ? (
              <li>+{used.length - 8} more columns</li>
            ) : null}
          </ul>
          {ignored.length > 0 ? (
            <p className="text-[11px]">
              Ignored:{" "}
              {ignored
                .slice(0, 4)
                .map((column) => column.display_name || column.original_name)
                .join(", ")}
              {ignored.length > 4 ? ` +${ignored.length - 4}` : ""}
            </p>
          ) : null}
        </>
      )}
    </div>
  )
}
