import type { ProductTourPlacement } from "@/features/product-tour/tour-steps"
import type { TourTargetRect } from "@/features/product-tour/use-tour-target-rect"

const GAP = 12
const CARD_WIDTH = 352
const CARD_HEIGHT_EST = 200

type CardPosition = {
  top: number
  left: number
}

function clamp(value: number, min: number, max: number) {
  return Math.min(max, Math.max(min, value))
}

/** Places the tip card near a target, or centered when there is no spotlight. */
export function resolveTourCardPosition(
  placement: ProductTourPlacement,
  rect: TourTargetRect | null,
  viewport: { width: number; height: number }
): CardPosition {
  if (!rect || placement === "center") {
    return {
      top: Math.max(24, (viewport.height - CARD_HEIGHT_EST) / 2),
      left: Math.max(16, (viewport.width - CARD_WIDTH) / 2),
    }
  }

  let top = rect.top
  let left = rect.left

  switch (placement) {
    case "top":
      top = rect.top - CARD_HEIGHT_EST - GAP
      left = rect.left + rect.width / 2 - CARD_WIDTH / 2
      break
    case "bottom":
      top = rect.top + rect.height + GAP
      left = rect.left + rect.width / 2 - CARD_WIDTH / 2
      break
    case "left":
      top = rect.top + rect.height / 2 - CARD_HEIGHT_EST / 2
      left = rect.left - CARD_WIDTH - GAP
      break
    case "right":
      top = rect.top + rect.height / 2 - CARD_HEIGHT_EST / 2
      left = rect.left + rect.width + GAP
      break
  }

  return {
    top: clamp(top, 16, Math.max(16, viewport.height - CARD_HEIGHT_EST - 16)),
    left: clamp(left, 16, Math.max(16, viewport.width - CARD_WIDTH - 16)),
  }
}
