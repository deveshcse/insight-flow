import type {
  Document,
  DocumentColumn,
  DocumentProfile,
} from "@/features/documents/types"

export function cloneColumns(columns: DocumentColumn[]): DocumentColumn[] {
  return columns.map((column) => ({
    ...column,
    sample_values: [...(column.sample_values || [])],
    empty_fill_strategy: column.empty_fill_strategy || "leave",
    empty_fill_value: column.empty_fill_value ?? null,
  }))
}

export function initialColumns(document: Document): DocumentColumn[] {
  if (document.columns_configured_at && document.columns?.length) {
    return cloneColumns(document.columns)
  }
  return []
}

export function reviewSnapshot(
  columns: DocumentColumn[],
  userContext: string,
  profile: DocumentProfile | null
) {
  return JSON.stringify({
    columns: cloneColumns(columns),
    user_context: userContext,
    file_profile: profile?.file_profile ?? null,
  })
}

export function countIgnoredRows(profile: DocumentProfile | null) {
  const ranges = profile?.file_profile?.ignored_row_ranges || []
  return ranges.reduce(
    (n, r) => n + Math.max(0, (r.end || 0) - (r.start || 0)),
    0
  )
}

export function withUserContext(
  profile: DocumentProfile | null,
  userContext: string
): DocumentProfile | null {
  if (!profile) return null
  return { ...profile, user_context: userContext.trim() || null }
}
