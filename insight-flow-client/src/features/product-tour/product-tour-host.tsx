"use client"

import { useEffect } from "react"
import { usePathname } from "next/navigation"

import { useIsLoggedIn } from "@/features/auth/hooks/use-is-logged-in"
import { useSession } from "@/features/auth/hooks/use-session"
import { useAuthStore } from "@/features/auth/store"
import { ProductTourOverlay } from "@/features/product-tour/product-tour-overlay"
import { TourPreparePreviewSheet } from "@/features/product-tour/tour-prepare-preview-sheet"
import { useProductTourStore } from "@/features/product-tour/store"

/** Auto-starts the first-run tour once on `/app*` using the DB preference flag. */
export function ProductTourHost() {
  const pathname = usePathname()
  const { isLoggedIn, isPending } = useIsLoggedIn()
  const session = useSession()
  const authTourCompleted = useAuthStore((s) =>
    Boolean(s.user?.product_tour_completed)
  )
  const isActive = useProductTourStore((s) => s.isActive)
  const start = useProductTourStore((s) => s.start)

  // Prefer Zustand (optimistic Skip/Done) so auto-start cannot race the PATCH.
  const tourCompleted =
    Boolean(session.data?.product_tour_completed) || authTourCompleted
  const needsTerms = Boolean(session.data?.needs_terms_acceptance)
  const sessionReady = Boolean(session.data) || session.isFetched

  useEffect(() => {
    if (isPending || !isLoggedIn || isActive) return
    if (!pathname?.startsWith("/app")) return
    if (!sessionReady || session.isLoading) return
    if (needsTerms || tourCompleted) return

    const timerId = window.setTimeout(() => start(), 700)
    return () => window.clearTimeout(timerId)
  }, [
    isPending,
    isLoggedIn,
    isActive,
    pathname,
    start,
    sessionReady,
    session.isLoading,
    needsTerms,
    tourCompleted,
  ])

  return (
    <>
      <TourPreparePreviewSheet />
      <ProductTourOverlay />
    </>
  )
}
