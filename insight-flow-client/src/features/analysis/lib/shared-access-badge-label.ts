/** Header badge copy for shared chat access (ask + add-to-report). */
export function sharedAccessBadgeLabel(
  allowAsk: boolean,
  allowAddToReport: boolean
): string {
  const capabilities: string[] = []
  if (allowAsk) capabilities.push("ask enabled")
  if (allowAddToReport) capabilities.push("add to report")
  if (capabilities.length === 0) return "Shared · view only"
  return `Shared · ${capabilities.join(" · ")}`
}
