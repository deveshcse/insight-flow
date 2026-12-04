"use client"

import Link from "next/link"

import { Button } from "@/components/ui/button"
import { Spinner } from "@/components/ui/spinner"
import { useIsLoggedIn } from "@/features/auth/hooks/use-is-logged-in"

/** Hero CTAs: guest Get started / Log in, or a single Continue into the app. */
export function MarketingHeroCtas() {
  const { isLoggedIn, isPending } = useIsLoggedIn()

  if (isPending) {
    return (
      <Button size="lg" disabled>
        <Spinner />
        Checking session…
      </Button>
    )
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
