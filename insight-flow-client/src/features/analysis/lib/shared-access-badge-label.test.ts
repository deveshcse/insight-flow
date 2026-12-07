import { describe, expect, it } from "vitest"

import { sharedAccessBadgeLabel } from "@/features/analysis/lib/shared-access-badge-label"

describe("sharedAccessBadgeLabel", () => {
  it("lists ask and add to report when both are on", () => {
    expect(sharedAccessBadgeLabel(true, true)).toBe(
      "Shared · ask enabled · add to report"
    )
  })

  it("lists only add to report when ask is off", () => {
    expect(sharedAccessBadgeLabel(false, true)).toBe("Shared · add to report")
  })

  it("lists only ask when add to report is off", () => {
    expect(sharedAccessBadgeLabel(true, false)).toBe("Shared · ask enabled")
  })

  it("falls back to view only when nothing is allowed", () => {
    expect(sharedAccessBadgeLabel(false, false)).toBe("Shared · view only")
  })
})
