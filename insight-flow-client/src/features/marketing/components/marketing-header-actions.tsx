"use client"

import Link from "next/link"

import { Button } from "@/components/ui/button"
import { Spinner } from "@/components/ui/spinner"
import { useIsLoggedIn } from "@/features/auth/hooks/use-is-logged-in"

/** Header CTAs: guest Log in / Get started, or Continue into the app. */
export function MarketingHeaderActions() {
  const { isLoggedIn, isPending } = useIsLoggedIn()

  if (isPending) {
    return (
      <Button size="sm" variant="outline" disabled>
        <Spinner className="size-3.5" />
        Checking…
      </Button>
    )
  }

  if (isLoggedIn) {
    return (
      <Button asChild size="sm">
        <Link href="/app">Continue</Link>
      </Button>
    )
  }

  return (
    <>
      <Button asChild variant="ghost" size="sm">
        <Link href="/login">Log in</Link>
      </Button>
      <Button asChild size="sm">
        <Link href="/register">Get started</Link>
      </Button>
    </>
  )
}
