"use client"

import { usePathname } from "next/navigation"

/** Raw share token from `/share/c/:token`, or null outside share routes. */
export function useSharePathToken(): string | null {
  const pathname = usePathname()
  const match = pathname.match(/^\/share\/c\/([^/]+)/)
  return match?.[1] ? decodeURIComponent(match[1]) : null
}
