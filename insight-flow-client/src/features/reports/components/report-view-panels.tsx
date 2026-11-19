"use client"

import { ReportItemCard } from "@/features/reports/components/report-item-card"
import { ReportSlideView } from "@/features/reports/components/report-slide-view"
import type { ReportViewMode } from "@/features/reports/store"
import type { ReportItem } from "@/features/reports/types"
import { cn } from "@/lib/utils"

type ReportViewPanelsProps = {
  reportId: string
  items: ReportItem[]
  viewMode: ReportViewMode
}

/** Both modes stay mounted and sized; opacity crossfade avoids remount jank. */
export function ReportViewPanels({
  reportId,
  items,
  viewMode,
}: ReportViewPanelsProps) {
  const pageActive = viewMode === "page"
  const slideActive = viewMode === "slide"

  return (
    <div className="relative min-h-0 flex-1">
      <div
        aria-hidden={!pageActive}
        className={cn(
          "absolute inset-0 overflow-y-auto transition-opacity duration-200 ease-out",
          pageActive
            ? "z-10 opacity-100"
            : "pointer-events-none z-0 opacity-0"
        )}
      >
        <div className="mx-auto flex w-full max-w-3xl flex-col gap-4 px-4 py-6">
          {items.map((item) => (
            <ReportItemCard key={item.id} reportId={reportId} item={item} />
          ))}
        </div>
      </div>
      <div
        aria-hidden={!slideActive}
        className={cn(
          "absolute inset-0 transition-opacity duration-200 ease-out",
          slideActive
            ? "z-10 opacity-100"
            : "pointer-events-none z-0 opacity-0"
        )}
      >
        <ReportSlideView
          reportId={reportId}
          items={items}
          active={slideActive}
        />
      </div>
    </div>
  )
}
