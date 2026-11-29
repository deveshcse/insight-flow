"use client"

import Link from "next/link"

import { Button } from "@/components/ui/button"
import { useIsLoggedIn } from "@/features/auth/hooks/use-is-logged-in"

/** Hero CTAs: guest Get started / Log in, or a single Continue into the app. */
export function MarketingHeroCtas() {
  const { isLoggedIn, isPending } = useIsLoggedIn()

  if (isPending) {
    return <div className="h-11 w-40" aria-hidden />
  }

  if (isLoggedIn) {
    return (
      <Button asChild size="lg">
        <Link href="/app">Continue</Link>
      </Button>
    )
  }

  return (
    <>
      <Button asChild size="lg">
        <Link href="/register">Get started</Link>
      </Button>
      <Button asChild size="lg" variant="outline">
        <Link href="/login">Log in</Link>
      </Button>
    </>
  )
}
