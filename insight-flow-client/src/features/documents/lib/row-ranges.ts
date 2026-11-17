export type RowRange = { start: number; end: number }
export type RowStatus = "keep" | "ignore"

export function rowInRanges(index: number, ranges: RowRange[]): boolean {
  return ranges.some((r) => index >= r.start && index < r.end)
}

export function buildKeepMask(
  total: number,
  usable: RowRange[],
  ignored: RowRange[]
): boolean[] {
  const keep = Array.from({ length: total }, (_, i) => {
    if (ignored.length && rowInRanges(i, ignored)) return false
    if (usable.length) return rowInRanges(i, usable)
    return true
  })
  return keep
}

export function compressKeepMask(keep: boolean[]): {
  usable: RowRange[]
  ignored: RowRange[]
} {
  const usable: RowRange[] = []
  const ignored: RowRange[] = []
  let i = 0
  while (i < keep.length) {
    const flag = keep[i]
    let j = i + 1
    while (j < keep.length && keep[j] === flag) j += 1
    ;(flag ? usable : ignored).push({ start: i, end: j })
    i = j
  }
  return { usable, ignored }
}

export function applyStatusOverrides(
  total: number,
  usable: RowRange[],
  ignored: RowRange[],
  overrides: Record<number, RowStatus>
): { usable: RowRange[]; ignored: RowRange[] } {
  const keep = buildKeepMask(total, usable, ignored)
  for (const [key, status] of Object.entries(overrides)) {
    const idx = Number(key)
    if (!Number.isFinite(idx) || idx < 0 || idx >= total) continue
    keep[idx] = status === "keep"
  }
  return compressKeepMask(keep)
}
