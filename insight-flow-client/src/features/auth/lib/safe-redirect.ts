const DEFAULT_REDIRECT = "/app"

/** Resolve a post-auth redirect from request search params (server-safe). */
export function getSafeRedirect(
  next: string | string[] | undefined,
  fallback = DEFAULT_REDIRECT
) {
  const value = Array.isArray(next) ? next[0] : next
  if (!value) return fallback
  if (!value.startsWith("/") || value.startsWith("//")) return fallback
  return value
}
