"use client"

import { Button } from "@/components/ui/button"
import { useActiveTourStepId } from "@/features/product-tour/use-active-tour-step-id"

const PREVIEW_COLUMNS = [
  { name: "order_date", type: "datetime", note: "Event date" },
  { name: "region", type: "string", note: "Sales region" },
  { name: "revenue", type: "number", note: "Line total" },
] as const

/** Non-interactive Prepare-data preview shown only during the tour prepare step. */
export function TourPreparePreviewSheet() {
  const stepId = useActiveTourStepId()
  if (stepId !== "prepare") return null

  return (
    <aside
      data-tour="prepare-data-sheet"
      aria-label="Prepare data preview"
      className="bg-popover text-popover-foreground border-border fixed inset-y-0 right-0 z-70 flex w-full max-w-xl flex-col border-l shadow-lg sm:max-w-3xl"
    >
      <div className="shrink-0 space-y-1 border-b px-4 py-4 pr-6">
        <h2 className="text-base font-semibold">Prepare data</h2>
        <p className="text-muted-foreground text-sm leading-relaxed">
          Demo of the profiling sidebar. After a real CSV upload you add file
          context, confirm columns, and choose empty-cell fills here.
        </p>
      </div>

      <div className="text-muted-foreground shrink-0 border-b px-4 py-2 text-xs">
        Example · 3 cols · structure profile ready
      </div>

      <div className="min-h-0 flex-1 space-y-3 overflow-y-auto p-4">
        <div className="rounded-lg border p-3">
          <p className="text-sm font-medium">File context</p>
          <p className="text-muted-foreground mt-1 text-xs leading-relaxed">
            e.g. “Monthly sales export; revenue is USD; ignore header totals.”
          </p>
        </div>
        <ul className="space-y-2">
          {PREVIEW_COLUMNS.map((column) => (
            <li key={column.name} className="rounded-lg border p-3">
              <div className="flex flex-wrap items-center gap-2">
                <span className="font-medium">{column.name}</span>
                <span className="text-muted-foreground text-xs">
                  {column.type}
                </span>
              </div>
              <p className="text-muted-foreground mt-1 text-xs">{column.note}</p>
            </li>
          ))}
        </ul>
      </div>

      <div className="flex shrink-0 justify-end border-t p-4">
        <Button type="button" size="sm" disabled>
          Save & use in chat
        </Button>
      </div>
    </aside>
  )
}
