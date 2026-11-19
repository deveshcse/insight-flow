"use client"

import { useEffect } from "react"
import { ChevronLeftIcon, ChevronRightIcon } from "lucide-react"

import { Button } from "@/components/ui/button"
import { ReportItemCard } from "@/features/reports/components/report-item-card"
import { useReportUiStore } from "@/features/reports/store"
import type { ReportItem } from "@/features/reports/types"

type ReportSlideViewProps = {
  reportId: string
  items: ReportItem[]
  active?: boolean
}

export function ReportSlideView({
  reportId,
  items,
  active = true,
}: ReportSlideViewProps) {
  const slideIndex = useReportUiStore((s) => s.slideIndex)
  const setSlideIndex = useReportUiStore((s) => s.setSlideIndex)
  const total = items.length
  const safeIndex = total === 0 ? 0 : Math.min(slideIndex, total - 1)
  const item = items[safeIndex]

  useEffect(() => {
    if (total === 0) {
      setSlideIndex(0)
      return
    }
    if (slideIndex > total - 1) {
      setSlideIndex(total - 1)
    }
  }, [slideIndex, total, setSlideIndex])

  useEffect(() => {
    if (!active || total === 0) return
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
        setSlideIndex(Math.max(0, safeIndex - 1))
      } else if (event.key === "ArrowRight") {
        event.preventDefault()
        setSlideIndex(Math.min(total - 1, safeIndex + 1))
      }
    }
    window.addEventListener("keydown", onKeyDown)
    return () => window.removeEventListener("keydown", onKeyDown)
  }, [active, safeIndex, total, setSlideIndex])

  if (!item) return null

  return (
    <div className="flex h-full min-h-0 flex-col">
      <div className="min-h-0 flex-1 overflow-y-auto">
        <div className="mx-auto flex w-full max-w-4xl flex-col justify-center px-4 py-6">
          <ReportItemCard reportId={reportId} item={item} presentation />
        </div>
      </div>
      <div className="flex shrink-0 items-center justify-center gap-3 border-t px-4 py-3">
        <Button
          type="button"
          variant="outline"
          size="sm"
          className="h-8 gap-1"
          disabled={safeIndex <= 0}
          onClick={() => setSlideIndex(Math.max(0, safeIndex - 1))}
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
          onClick={() => setSlideIndex(Math.min(total - 1, safeIndex + 1))}
        >
          Next
          <ChevronRightIcon className="size-3.5" />
        </Button>
      </div>
    </div>
  )
}
