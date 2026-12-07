"use client"

import { useEffect } from "react"
import { usePathname } from "next/navigation"

import { useIsLoggedIn } from "@/features/auth/hooks/use-is-logged-in"
import { ProductTourOverlay } from "@/features/product-tour/product-tour-overlay"
import { TourPreparePreviewSheet } from "@/features/product-tour/tour-prepare-preview-sheet"
import { hasCompletedProductTour } from "@/features/product-tour/tour-storage"
import { useProductTourStore } from "@/features/product-tour/store"

/** Auto-starts the first-run tour once on `/app*`; renders the overlay while active. */
export function ProductTourHost() {
  const pathname = usePathname()
  const { isLoggedIn, isPending } = useIsLoggedIn()
  const isActive = useProductTourStore((s) => s.isActive)
  const start = useProductTourStore((s) => s.start)

  useEffect(() => {
    if (isPending || !isLoggedIn || isActive) return
    if (!pathname?.startsWith("/app")) return
    if (hasCompletedProductTour()) return

    const timerId = window.setTimeout(() => {
      if (hasCompletedProductTour()) return
      start()
    }, 700)

    return () => window.clearTimeout(timerId)
  }, [isPending, isLoggedIn, isActive, pathname, start])

  return (
    <>
      <TourPreparePreviewSheet />
      <ProductTourOverlay />
    </>
  )
}
