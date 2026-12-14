/** Coerce scatter rows to numeric x/y; drop non-finite points. */

function asFiniteNumber(value: unknown): number | null {
  if (typeof value === "number" && Number.isFinite(value)) return value
  if (typeof value === "string" && value.trim() !== "") {
    const parsed = Number(value)
    if (Number.isFinite(parsed)) return parsed
  }
  return null
}

export function coerceScatterPoints(
  data: Record<string, unknown>[],
  xKey: string,
  yKey: string
): Record<string, unknown>[] {
  const points: Record<string, unknown>[] = []
  for (const row of data) {
    const x = asFiniteNumber(row[xKey])
    const y = asFiniteNumber(row[yKey])
    if (x == null || y == null) continue
    points.push({ ...row, [xKey]: x, [yKey]: y })
  }
  return points
}
