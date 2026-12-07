"use client"

import { useEffect, useMemo } from "react"
import { createPortal } from "react-dom"

import { ProductTourCard } from "@/features/product-tour/product-tour-card"
import { resolveTourCardPosition } from "@/features/product-tour/tour-card-position"
import { PRODUCT_TOUR_STEPS } from "@/features/product-tour/tour-steps"
import { useProductTourStore } from "@/features/product-tour/store"
import { useTourTargetRect } from "@/features/product-tour/use-tour-target-rect"

export function ProductTourOverlay() {
  const isActive = useProductTourStore((s) => s.isActive)
  const stepIndex = useProductTourStore((s) => s.stepIndex)
  const next = useProductTourStore((s) => s.next)
  const back = useProductTourStore((s) => s.back)
  const dismiss = useProductTourStore((s) => s.dismiss)

  const step = PRODUCT_TOUR_STEPS[stepIndex]
  const rect = useTourTargetRect(step?.target, isActive && Boolean(step?.target))

  useEffect(() => {
    if (!isActive) return
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") dismiss()
    }
    window.addEventListener("keydown", onKey)
    return () => window.removeEventListener("keydown", onKey)
  }, [isActive, dismiss])

  const cardStyle = useMemo(() => {
    if (typeof window === "undefined") return undefined
    const pos = resolveTourCardPosition(step?.placement ?? "center", rect, {
      width: window.innerWidth,
      height: window.innerHeight,
    })
    return {
      position: "fixed" as const,
      top: pos.top,
      left: pos.left,
      zIndex: 62,
    }
  }, [step?.placement, rect])

  if (!isActive || !step || typeof document === "undefined") return null

  return createPortal(
    <div className="fixed inset-0 z-[60]">
      {rect ? (
        <>
          <div
            className="absolute inset-0"
            aria-hidden
            onClick={dismiss}
          />
          <div
            aria-hidden
            className="pointer-events-none absolute rounded-xl ring-2 ring-background"
            style={{
              top: rect.top,
              left: rect.left,
              width: rect.width,
              height: rect.height,
              boxShadow: "0 0 0 9999px rgba(0,0,0,0.5)",
            }}
          />
        </>
      ) : (
        <div
          className="absolute inset-0 bg-black/50"
          aria-hidden
          onClick={dismiss}
        />
      )}
      <ProductTourCard
        step={step}
        stepIndex={stepIndex}
        style={cardStyle}
        onBack={back}
        onNext={next}
        onSkip={dismiss}
      />
    </div>,
    document.body
  )
}
