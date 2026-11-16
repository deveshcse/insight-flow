import { NextResponse } from "next/server"
import type { NextRequest } from "next/server"

/** Session is enforced in RestoreSession (access token / refresh). */
export function proxy(_request: NextRequest) {
  return NextResponse.next()
}

export const config = {
  matcher: ["/app", "/app/:path*"],
}
