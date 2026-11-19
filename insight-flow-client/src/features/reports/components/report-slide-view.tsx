"use client"

import { useEffect, useState } from "react"
import { ChevronLeftIcon, ChevronRightIcon } from "lucide-react"

import { Button } from "@/components/ui/button"
import { ReportItemCard } from "@/features/reports/components/report-item-card"
import type { ReportItem } from "@/features/reports/types"

type ReportSlideViewProps = {
  reportId: string
  items: ReportItem[]
}

export function ReportSlideView({ reportId, items }: ReportSlideViewProps) {
  const [index, setIndex] = useState(0)
  const total = items.length
  const safeIndex = total === 0 ? 0 : Math.min(index, total - 1)
  const item = items[safeIndex]

  useEffect(() => {
    setIndex((current) => {
      if (total === 0) return 0
      return Math.min(current, total - 1)
    })
  }, [total])

  useEffect(() => {
    if (total === 0) return
    const onKeyDown = (event: KeyboardEvent) => {
      const target = event.target as HTMLElement | null
      if (
        target &&
        (target.tagName === "INPUT" ||
          target.tagName === "TEXTAREA" ||
          target.isContentEditable)
      ) {
        return
      }
      if (event.key === "ArrowLeft") {
        event.preventDefault()
        setIndex((i) => Math.max(0, i - 1))
      } else if (event.key === "ArrowRight") {
        event.preventDefault()
        setIndex((i) => Math.min(total - 1, i + 1))
      }
    }
    window.addEventListener("keydown", onKeyDown)
    return () => window.removeEventListener("keydown", onKeyDown)
  }, [total])

  if (!item) return null

  return (
    <div className="flex h-full min-h-0 flex-col">
      <div className="min-h-0 flex-1 overflow-y-auto">
        <div className="mx-auto flex w-full max-w-4xl flex-col justify-center px-4 py-6">
          <ReportItemCard
            reportId={reportId}
            item={item}
            presentation
          />
        </div>
      </div>
      <div className="flex shrink-0 items-center justify-center gap-3 border-t px-4 py-3">
        <Button
          type="button"
          variant="outline"
          size="sm"
          className="h-8 gap-1"
          disabled={safeIndex <= 0}
          onClick={() => setIndex((i) => Math.max(0, i - 1))}
        >
          <ChevronLeftIcon className="size-3.5" />
          Prev
        </Button>
        <p className="min-w-16 text-center text-xs tabular-nums text-muted-foreground">
          {safeIndex + 1} / {total}
        </p>
        <Button
          type="button"
          variant="outline"
          size="sm"
          className="h-8 gap-1"
          disabled={safeIndex >= total - 1}
          onClick={() => setIndex((i) => Math.min(total - 1, i + 1))}
        >
          Next
          <ChevronRightIcon className="size-3.5" />
        </Button>
      </div>
    </div>
  )
}
