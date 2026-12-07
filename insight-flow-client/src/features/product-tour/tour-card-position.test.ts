import { describe, expect, it } from "vitest"

import { resolveTourCardPosition } from "@/features/product-tour/tour-card-position"

const viewport = { width: 1200, height: 800 }

describe("resolveTourCardPosition", () => {
  it("centers when placement is center or target is missing", () => {
    const centered = resolveTourCardPosition("center", null, viewport)
    expect(centered.left).toBeGreaterThan(400)
    expect(centered.top).toBeGreaterThan(200)

    const missing = resolveTourCardPosition("top", null, viewport)
    expect(missing.left).toBe(centered.left)
    expect(missing.top).toBe(centered.top)
  })

  it("places the card above a target for top placement", () => {
    const pos = resolveTourCardPosition(
      "top",
      { top: 500, left: 400, width: 200, height: 40 },
      viewport
    )
    expect(pos.top).toBeLessThan(500)
    expect(pos.left).toBeGreaterThan(0)
  })

  it("clamps into the viewport", () => {
    const pos = resolveTourCardPosition(
      "right",
      { top: 10, left: 1100, width: 80, height: 40 },
      viewport
    )
    expect(pos.left).toBeLessThanOrEqual(viewport.width - 16)
    expect(pos.top).toBeGreaterThanOrEqual(16)
  })
})
