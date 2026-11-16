import { cookies } from "next/headers"
import { redirect } from "next/navigation"

const REFRESH_COOKIE_NAME = "refresh_token"

/** Server-side gate: no refresh cookie means no session to restore. */
export async function requireAuth(nextPath: string) {
  const cookieStore = await cookies()
  const refreshToken = cookieStore.get(REFRESH_COOKIE_NAME)?.value

  if (!refreshToken) {
    redirect(`/login?next=${encodeURIComponent(nextPath)}`)
  }
}
