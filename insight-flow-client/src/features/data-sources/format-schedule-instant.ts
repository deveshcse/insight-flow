/** Format an ISO instant as a UTC wall clock with an explicit UTC suffix. */
export function formatScheduleInstantUtc(
  iso: string | null | undefined
): string | null {
  if (!iso) return null
  const date = new Date(iso)
  if (Number.isNaN(date.getTime())) return null
  const formatted = date.toLocaleString(undefined, {
    timeZone: "UTC",
    year: "numeric",
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  })
  return `${formatted} UTC`
}
