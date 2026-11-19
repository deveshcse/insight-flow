"use client"

import { Label } from "@/components/ui/label"
import { Textarea } from "@/components/ui/textarea"
import type { DocumentProfile } from "@/features/documents/types"

type ColumnReviewFileContextProps = {
  userContext: string
  onUserContextChange: (value: string) => void
  profile: DocumentProfile | null
  ignoredRows: number
}

export function ColumnReviewFileContext({
  userContext,
  onUserContextChange,
  profile,
  ignoredRows,
}: ColumnReviewFileContextProps) {
  const findings = profile?.file_profile?.findings || []
  const status = profile?.file_profile?.analysis_status

  return (
    <div className="space-y-3 border-b p-4">
      <div className="space-y-1.5">
        <Label htmlFor="file-user-context">About this file</Label>
        <Textarea
          id="file-user-context"
          value={userContext}
          rows={4}
          placeholder="Business meaning, join keys, quirks, units, what to exclude…"
          className="w-full max-w-full min-w-0 resize-y wrap-break-words field-sizing:fixed"
          onChange={(event) => onUserContextChange(event.target.value)}
        />
        <p className="text-xs text-muted-foreground">
          Stored with this file and passed to the analyst agents as context — not
          the full CSV.
        </p>
      </div>

      {profile?.file_profile ? (
        <div className="rounded-md border border-border/70 bg-muted/30 px-3 py-2 text-xs text-muted-foreground">
          <p>
            Structure scan: {status || "ready"}
            {profile.row_count
              ? ` · ${profile.row_count.toLocaleString()} rows`
              : null}
            {ignoredRows
              ? ` · ${ignoredRows.toLocaleString()} rows auto-ignored`
              : " · no rows auto-ignored"}
          </p>
          {findings.length ? (
            <ul className="mt-1 list-disc space-y-0.5 pl-4">
              {findings.slice(0, 4).map((finding) => (
                <li key={finding} className="wrap-break-words">
                  {finding}
                </li>
              ))}
            </ul>
          ) : null}
          {profile.file_profile.data_handling ? (
            <p className="mt-1 wrap-break-words">
              {profile.file_profile.data_handling}
            </p>
          ) : null}
        </div>
      ) : null}
    </div>
  )
}
