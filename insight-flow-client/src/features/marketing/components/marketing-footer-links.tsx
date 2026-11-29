"use client"

import Link from "next/link"

import { useIsLoggedIn } from "@/features/auth/hooks/use-is-logged-in"

/** Footer auth links: guest Log in / Sign up, or Continue into the app. */
export function MarketingFooterLinks() {
  const { isLoggedIn, isPending } = useIsLoggedIn()

  if (isPending) {
    return null
  }

  if (isLoggedIn) {
    return (
      <Link href="/app" className="hover:text-foreground">
        Continue
      </Link>
    )
  }

  return (
    <>
      <Link href="/login" className="hover:text-foreground">
        Log in
      </Link>
      <Link href="/register" className="hover:text-foreground">
        Sign up
      </Link>
    </>
  )
}
