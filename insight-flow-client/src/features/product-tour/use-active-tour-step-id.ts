"use client"

import { PRODUCT_TOUR_STEPS } from "@/features/product-tour/tour-steps"
import { useProductTourStore } from "@/features/product-tour/store"

/** Active tour step id, or null when the tour is idle. */
export function useActiveTourStepId(): string | null {
  const isActive = useProductTourStore((s) => s.isActive)
  const stepIndex = useProductTourStore((s) => s.stepIndex)
  if (!isActive) return null
  return PRODUCT_TOUR_STEPS[stepIndex]?.id ?? null
}
