"use client"

import { Badge } from "@/components/ui/badge"
import { Checkbox } from "@/components/ui/checkbox"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Textarea } from "@/components/ui/textarea"
import type {
  DocumentColumn,
  EmptyFillStrategy,
} from "@/features/documents/types"
import { cn } from "@/lib/utils"

const FILL_OPTIONS: { value: EmptyFillStrategy; label: string; numeric?: boolean }[] =
  [
    { value: "leave", label: "Leave empty (NaN)" },
    { value: "constant", label: "Constant value" },
    { value: "mean", label: "Mean", numeric: true },
    { value: "median", label: "Median", numeric: true },
    { value: "mode", label: "Mode (most common)" },
    { value: "zero", label: "Zero", numeric: true },
    { value: "empty_string", label: "Empty string" },
  ]

type ColumnReviewColumnCardProps = {
  column: DocumentColumn
  onChange: (patch: Partial<DocumentColumn>) => void
}

function isNumericColumn(column: DocumentColumn) {
  const dtype = (column.dtype || "").toLowerCase()
  const role = (column.role || "").toLowerCase()
  return (
    role === "number" ||
    dtype.includes("int") ||
    dtype.includes("float") ||
    dtype.includes("number") ||
    dtype.includes("double")
  )
}

export function ColumnReviewColumnCard({
  column,
  onChange,
}: ColumnReviewColumnCardProps) {
  const numeric = isNumericColumn(column)
  const strategy = column.empty_fill_strategy || "leave"

  return (
    <li
      className={cn(
        "box-border w-full min-w-0 rounded-lg border p-3",
        column.is_ignored
          ? "border-dashed border-border/80 bg-muted/40 opacity-80"
          : "border-border"
      )}
    >
      <div className="mb-2 flex min-w-0 flex-wrap items-center gap-2">
        <span className="min-w-0 wrap-break-words font-medium text-foreground">
          {column.original_name}
        </span>
        {column.dtype ? <Badge variant="secondary">{column.dtype}</Badge> : null}
        {column.role ? <Badge variant="outline">{column.role}</Badge> : null}
        {column.is_ignored ? (
          <Badge variant="destructive">Ignored</Badge>
        ) : (
          <Badge>Used</Badge>
        )}
        {column.null_count > 0 ? (
          <Badge variant="outline">{column.null_count} empty</Badge>
        ) : null}
      </div>

      <div className="grid min-w-0 gap-3 sm:grid-cols-2">
        <div className="min-w-0 space-y-1.5">
          <Label htmlFor={`display-${column.position}`}>Display name</Label>
          <Input
            id={`display-${column.position}`}
            className="w-full max-w-full min-w-0"
            value={column.display_name}
            onChange={(event) =>
              onChange({ display_name: event.target.value })
            }
          />
        </div>
        <div className="flex min-w-0 items-end gap-2 pb-1">
          <Checkbox
            id={`ignore-${column.position}`}
            checked={column.is_ignored}
            onCheckedChange={(checked) =>
              onChange({
                is_ignored: Boolean(checked),
                ignore_reason: checked
                  ? column.ignore_reason || "Excluded from analysis by user"
                  : null,
                empty_fill_strategy: checked
                  ? "leave"
                  : column.empty_fill_strategy || "leave",
              })
            }
          />
          <Label htmlFor={`ignore-${column.position}`}>
            Ignore for analysis
          </Label>
        </div>
      </div>

      <div className="mt-3 min-w-0 space-y-1.5">
        <Label htmlFor={`desc-${column.position}`}>Description</Label>
        <Textarea
          id={`desc-${column.position}`}
          value={column.description || ""}
          rows={2}
          placeholder="What this column means…"
          className="max-h-28 w-full max-w-full min-w-0 resize-y overflow-y-auto wrap-break-words field-sizing:fixed"
          onChange={(event) =>
            onChange({ description: event.target.value || null })
          }
        />
      </div>

      {!column.is_ignored ? (
        <div className="mt-3 grid min-w-0 gap-3 sm:grid-cols-2">
          <div className="min-w-0 space-y-1.5">
            <Label htmlFor={`fill-${column.position}`}>Empty cells</Label>
            <select
              id={`fill-${column.position}`}
              className="border-input bg-background h-9 w-full min-w-0 rounded-md border px-3 text-sm"
              value={strategy}
              onChange={(event) => {
                const next = event.target.value as EmptyFillStrategy
                onChange({
                  empty_fill_strategy: next,
                  empty_fill_value:
                    next === "constant" ? column.empty_fill_value || "" : null,
                })
              }}
            >
              {FILL_OPTIONS.filter((opt) => !opt.numeric || numeric).map(
                (opt) => (
                  <option key={opt.value} value={opt.value}>
                    {opt.label}
                  </option>
                )
              )}
            </select>
          </div>
          {strategy === "constant" ? (
            <div className="min-w-0 space-y-1.5">
              <Label htmlFor={`fill-value-${column.position}`}>
                Fill value
              </Label>
              <Input
                id={`fill-value-${column.position}`}
                className="w-full max-w-full min-w-0"
                value={column.empty_fill_value || ""}
                placeholder="Value for empty cells"
                onChange={(event) =>
                  onChange({ empty_fill_value: event.target.value })
                }
              />
            </div>
          ) : null}
        </div>
      ) : (
        <div className="mt-3 min-w-0 space-y-1.5">
          <Label htmlFor={`reason-${column.position}`}>Ignore reason</Label>
          <Textarea
            id={`reason-${column.position}`}
            value={column.ignore_reason || ""}
            rows={2}
            className="max-h-24 w-full max-w-full min-w-0 resize-y overflow-y-auto wrap-break-words field-sizing:fixed"
            onChange={(event) =>
              onChange({ ignore_reason: event.target.value || null })
            }
          />
        </div>
      )}

      {column.sample_values?.length ? (
        <p className="mt-2 truncate text-xs text-muted-foreground">
          Samples:{" "}
          {column.sample_values
            .slice(0, 4)
            .map((value) => String(value))
            .join(", ")}
        </p>
      ) : null}
    </li>
  )
}
