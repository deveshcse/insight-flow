import { NextResponse } from "next/server"
import type { NextRequest } from "next/server"

// Placeholder for auth redirects — wire up when token cookies are ready.
export function middleware(_request: NextRequest) {
  return NextResponse.next()
}

export const config = {
  matcher: ["/dashboard/:path*"],
}
