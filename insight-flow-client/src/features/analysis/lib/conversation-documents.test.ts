import { describe, expect, it } from "vitest"

import { documentsFromConversation } from "@/features/analysis/lib/conversation-documents"
import type { ConversationDetail } from "@/features/analysis/types"
import type { Document } from "@/features/documents/types"

const baseConversation = {
  id: "c1",
  title: "Chat",
  document_id: null,
  thread_id: "thread-1",
  documents: [],
  messages: [],
  created_at: "2026-01-01T00:00:00Z",
  updated_at: "2026-01-01T00:00:00Z",
} satisfies ConversationDetail

const fullDocument = {
  id: "d1",
  filename: "sales.csv",
  file_type: "csv",
  size_bytes: 12,
  profile: null,
  profiled_at: null,
  columns_configured_at: null,
  columns: [],
  created_at: "2026-01-01T00:00:00Z",
} satisfies Document

describe("documentsFromConversation", () => {
  it("falls back to document_id when links are empty", () => {
    const conversation = {
      ...baseConversation,
      document_id: "d1",
      documents: [],
    }
    expect(documentsFromConversation(conversation, [fullDocument])).toEqual([
      fullDocument,
    ])
    expect(documentsFromConversation(conversation, [])).toEqual([])
  })

  it("prefers full document rows and synthesizes stubs for missing ones", () => {
    const conversation = {
      ...baseConversation,
      documents: [
        {
          id: "d1",
          filename: "sales.csv",
          file_type: "csv",
          rag_status: null,
          columns_configured_at: null,
        },
        {
          id: "d2",
          filename: "notes.pdf",
          file_type: "pdf",
          rag_status: "ready",
          columns_configured_at: null,
        },
      ],
    }

    const result = documentsFromConversation(conversation, [fullDocument])
    expect(result[0]).toBe(fullDocument)
    expect(result[1]).toMatchObject({
      id: "d2",
      filename: "notes.pdf",
      file_type: "pdf",
      profile: { rag_status: "ready" },
      created_at: conversation.created_at,
    })
  })
})
