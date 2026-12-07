import { afterEach, describe, expect, it, vi } from "vitest"

import { absoluteShareUrl } from "@/features/analysis/lib/absolute-share-url"

describe("absoluteShareUrl", () => {
  afterEach(() => {
    vi.unstubAllGlobals()
  })

  it("prefixes the browser origin when available", () => {
    vi.stubGlobal("window", {
      location: { origin: "https://app.example.com" },
    })
    expect(absoluteShareUrl("/share/c/tok")).toBe(
      "https://app.example.com/share/c/tok"
    )
  })

  it("returns the path when origin is unavailable", () => {
    vi.stubGlobal("window", { location: {} })
    expect(absoluteShareUrl("/share/c/tok")).toBe("/share/c/tok")
  })
})
