import { describe, expect, it } from "vitest"

import { analysisKeys } from "@/features/analysis/api/query-keys"

describe("analysisKeys", () => {
  it("nests conversation share under the conversation id", () => {
    expect(analysisKeys.conversationShare("conv-1")).toEqual([
      "analysis",
      "conversations",
      "conv-1",
      "share",
    ])
  })

  it("keeps public shared tokens outside authenticated conversation keys", () => {
    expect(analysisKeys.sharedConversation("tok-abc")).toEqual([
      "analysis",
      "shared",
      "tok-abc",
    ])
  })

  it("scopes suggestions and llm options under analysis", () => {
    expect(analysisKeys.suggestions("doc-9")).toEqual([
      "analysis",
      "suggestions",
      "doc-9",
    ])
    expect(analysisKeys.llmOptions()).toEqual(["analysis", "llm-options"])
  })
})
