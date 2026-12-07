/** Build an absolute share URL when a browser origin is available. */
export function absoluteShareUrl(path: string): string {
  if (typeof window !== "undefined" && window.location?.origin) {
    return `${window.location.origin}${path}`
  }
  return path
}
