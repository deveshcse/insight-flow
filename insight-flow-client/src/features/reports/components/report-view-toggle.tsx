"use client"

import { LayoutListIcon, PresentationIcon } from "lucide-react"

import { Button } from "@/components/ui/button"
import type { ReportViewMode } from "@/features/reports/store"
import { cn } from "@/lib/utils"

type ReportViewToggleProps = {
  mode: ReportViewMode
  onModeChange: (mode: ReportViewMode) => void
  disabled?: boolean
}

export function ReportViewToggle({
  mode,
  onModeChange,
  disabled,
}: ReportViewToggleProps) {
  return (
    <div
      role="group"
      aria-label="Report view"
      className="flex h-8 shrink-0 items-center rounded-md border border-border p-0.5"
    >
      <Button
        type="button"
        variant="ghost"
        size="sm"
        disabled={disabled}
        aria-pressed={mode === "page"}
        className={cn(
          "h-7 gap-1.5 px-2 text-xs",
          mode === "page" && "bg-muted text-foreground"
        )}
        onClick={() => onModeChange("page")}
      >
        <LayoutListIcon className="size-3.5" />
        Page
      </Button>
      <Button
        type="button"
        variant="ghost"
        size="sm"
        disabled={disabled}
        aria-pressed={mode === "slide"}
        className={cn(
          "h-7 gap-1.5 px-2 text-xs",
          mode === "slide" && "bg-muted text-foreground"
        )}
        onClick={() => onModeChange("slide")}
      >
        <PresentationIcon className="size-3.5" />
        Slide
      </Button>
    </div>
  )
}
