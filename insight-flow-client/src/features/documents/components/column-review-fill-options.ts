import type {
  DocumentColumn,
  EmptyFillStrategy,
} from "@/features/documents/types"

export type FillOption = {
  value: EmptyFillStrategy
  label: string
  numeric?: boolean
  categorical?: boolean
}

export const FILL_OPTIONS: FillOption[] = [
  { value: "leave", label: "Leave empty (NaN)" },
  { value: "other", label: "Other (new category)", categorical: true },
  { value: "mode", label: "Mode (most common)" },
  { value: "constant", label: "Constant value" },
  { value: "mean", label: "Mean", numeric: true },
  { value: "median", label: "Median", numeric: true },
  { value: "zero", label: "Zero", numeric: true },
  { value: "empty_string", label: "Empty string", categorical: true },
]

export function isNumericColumn(column: DocumentColumn) {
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

export function fillOptionsFor(column: DocumentColumn): FillOption[] {
  const numeric = isNumericColumn(column)
  return FILL_OPTIONS.filter((opt) => {
    if (opt.numeric) return numeric
    if (opt.categorical) return !numeric
    return true
  })
}
