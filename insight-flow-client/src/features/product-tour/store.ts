import { create } from "zustand"

import { PRODUCT_TOUR_STEP_COUNT } from "@/features/product-tour/tour-steps"
import { setProductTourCompleted } from "@/features/product-tour/tour-persistence"

type ProductTourState = {
  isActive: boolean
  stepIndex: number
  start: () => void
  next: () => void
  back: () => void
  dismiss: () => void
}

export const useProductTourStore = create<ProductTourState>((set, get) => ({
  isActive: false,
  stepIndex: 0,
  start: () => {
    void setProductTourCompleted(false)
    set({ isActive: true, stepIndex: 0 })
  },
  next: () => {
    const { stepIndex } = get()
    if (stepIndex >= PRODUCT_TOUR_STEP_COUNT - 1) {
      void setProductTourCompleted(true)
      set({ isActive: false, stepIndex: 0 })
      return
    }
    set({ stepIndex: stepIndex + 1 })
  },
  back: () => {
    const { stepIndex } = get()
    if (stepIndex <= 0) return
    set({ stepIndex: stepIndex - 1 })
  },
  dismiss: () => {
    void setProductTourCompleted(true)
    set({ isActive: false, stepIndex: 0 })
  },
}))
