import type { SchemaTable } from "@/features/data-sources/types"

type SchemaTableCardProps = {
  table: SchemaTable
}

function formatNullFraction(value: number | null | undefined): string | null {
  if (value == null) return null
  return `${Math.round(value * 100)}% null`
}

export function SchemaTableCard({ table }: SchemaTableCardProps) {
  return (
    <li className="min-w-0 overflow-hidden rounded-xl border border-border/60 p-4">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <p className="min-w-0 break-all text-sm font-medium">{table.name}</p>
        <p className="text-xs text-muted-foreground">
          {table.profiled
            ? table.row_count == null
              ? "Profiled"
              : `${table.row_count.toLocaleString()} rows`
            : table.profile_error
              ? "Profile failed"
              : "Not profiled"}
        </p>
      </div>
      {table.profile_error ? (
        <p className="mt-1 text-xs text-destructive">{table.profile_error}</p>
      ) : null}
      <ul className="mt-3 grid gap-2">
        {table.columns.map((column) => {
          const nullLabel = formatNullFraction(column.null_fraction)
          const range =
            column.min_value != null || column.max_value != null
              ? `${column.min_value ?? "—"} → ${column.max_value ?? "—"}`
              : null
          const samples = (column.sample_values || []).slice(0, 3).join(", ")
          return (
            <li key={column.name} className="min-w-0 text-xs">
              <p className="break-all font-medium">
                {column.name}{" "}
                <span className="font-normal text-muted-foreground">
                  {column.data_type}
                </span>
              </p>
              <p className="mt-0.5 wrap-break-words text-muted-foreground">
                {[
                  nullLabel,
                  column.distinct_count != null
                    ? `${column.distinct_count} distinct`
                    : null,
                  range,
                  samples ? `e.g. ${samples}` : null,
                ]
                  .filter(Boolean)
                  .join(" · ") || (column.nullable ? "nullable" : "required")}
              </p>
            </li>
          )
        })}
      </ul>
    </li>
  )
}
