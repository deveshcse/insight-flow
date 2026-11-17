"use client"

import {
  createColumnHelper,
  tableFeatures,
} from "@tanstack/react-table"

import { Checkbox } from "@/components/ui/checkbox"
import type { RowStatus } from "@/features/documents/lib/row-ranges"

import type { RowView } from "./document-data-review-types"

const features = tableFeatures({})
const helper = createColumnHelper<typeof features, RowView>()

export { features }

export function buildDataReviewColumns(
  columnNames: string[],
  onOverride: (rowIndex: number, status: RowStatus) => void
) {
  return helper.columns([
    helper.display({
      id: "keep",
      header: "Keep",
      cell: ({ row }) => {
        const item = row.original
        const kept = item.effective === "keep"
        return (
          <Checkbox
            key={`${item.row_index}-${item.effective}`}
            checked={kept}
            onCheckedChange={(checked) => {
              onOverride(
                item.row_index,
                checked === true ? "keep" : "ignore"
              )
            }}
            aria-label={
              kept
                ? `Keep row ${item.row_index}`
                : `Ignored row ${item.row_index} (unchecked = ignore)`
            }
          />
        )
      },
    }),
    helper.accessor("row_index", {
      header: "#",
      cell: ({ getValue }) => (
        <span className="font-mono text-xs text-muted-foreground">
          {getValue()}
        </span>
      ),
    }),
    ...columnNames.map((name) =>
      helper.accessor((row) => row.values[name], {
        id: name,
        header: name,
        cell: ({ getValue }) => {
          const value = getValue()
          const text = value == null || value === "" ? "—" : String(value)
          return (
            <span className="block max-w-[10rem] truncate" title={text}>
              {text}
            </span>
          )
        },
      })
    ),
  ])
}
