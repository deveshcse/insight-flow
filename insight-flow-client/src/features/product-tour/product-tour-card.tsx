"use client"

import type { CSSProperties } from "react"

import { Button } from "@/components/ui/button"
import type { ProductTourStep } from "@/features/product-tour/tour-steps"
import { PRODUCT_TOUR_STEP_COUNT } from "@/features/product-tour/tour-steps"
import { cn } from "@/lib/utils"

type ProductTourCardProps = {
  step: ProductTourStep
  stepIndex: number
  style?: CSSProperties
  className?: string
  onBack: () => void
  onNext: () => void
  onSkip: () => void
}

export function ProductTourCard({
  step,
  stepIndex,
  style,
  className,
  onBack,
  onNext,
  onSkip,
}: ProductTourCardProps) {
  const isLast = stepIndex >= PRODUCT_TOUR_STEP_COUNT - 1
  const isFirst = stepIndex <= 0

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="product-tour-title"
      style={style}
      className={cn(
        "bg-background text-foreground border-border w-[min(100vw-2rem,22rem)] rounded-xl border p-4 shadow-lg",
        className
      )}
    >
      <p className="text-muted-foreground mb-2 text-xs font-medium tracking-wide uppercase">
        Step {stepIndex + 1} of {PRODUCT_TOUR_STEP_COUNT}
      </p>
      <h2 id="product-tour-title" className="text-base font-semibold tracking-tight">
        {step.title}
      </h2>
      <p className="text-muted-foreground mt-1.5 text-sm leading-relaxed">
        {step.body}
      </p>
      <div className="mt-4 flex items-center justify-between gap-2">
        <Button type="button" variant="ghost" size="sm" onClick={onSkip}>
          Skip
        </Button>
        <div className="flex items-center gap-2">
          <Button
            type="button"
            variant="outline"
            size="sm"
            disabled={isFirst}
            onClick={onBack}
          >
            Back
          </Button>
          <Button type="button" size="sm" onClick={onNext}>
            {isLast ? "Done" : "Next"}
          </Button>
        </div>
      </div>
    </div>
  )
}
