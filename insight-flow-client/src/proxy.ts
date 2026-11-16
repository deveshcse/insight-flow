import { NextResponse } from "next/server"
import type { NextRequest } from "next/server"

const REFRESH_COOKIE_NAME = "refresh_token"

/** Soft gate: no refresh cookie means no session to restore. */
export function proxy(request: NextRequest) {
  const refreshToken = request.cookies.get(REFRESH_COOKIE_NAME)?.value
  if (!refreshToken) {
    const login = new URL("/login", request.url)
    login.searchParams.set("next", request.nextUrl.pathname)
    return NextResponse.redirect(login)
  }

  return NextResponse.next()
}

export const config = {
  matcher: ["/app", "/app/:path*"],
}
