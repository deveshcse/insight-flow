"use client"

import { useCallback, useEffect, useRef } from "react"
import { useRouter } from "next/navigation"
import { toast } from "sonner"

import { useAguiRun } from "@/features/analysis/hooks/use-agui-run"
import type { SuggestedQuestion } from "@/features/analysis/types"
import type { Document } from "@/features/documents/types"

/** Ask / HITL resume wiring on top of useAguiRun. */
export function useChatAsk(conversationId: string | null) {
  const router = useRouter()
  const agui = useAguiRun()
  const { run, resolveApproval, resetLive, error, pendingApproval } = agui
  const pendingApprovalRef = useRef(pendingApproval)
  pendingApprovalRef.current = pendingApproval

  // Reset live timeline only when switching conversations — not when HITL
  // approval is cleared at the start of resume (that used to wipe in-flight UI
  // and interacted badly with Strict Mode / HMR dep-array size changes).
  useEffect(() => {
    const pending = pendingApprovalRef.current
    if (
      pending &&
      (!conversationId || pending.conversationId === conversationId)
    ) {
      return
    }
    resetLive()
  }, [conversationId, resetLive])

  useEffect(() => {
    if (error) toast.error(error)
  }, [error])

  const ask = useCallback(
    async (payload: { question: string; documents: Document[] }) => {
      try {
        const documentIds = payload.documents.map((d) => d.id)
        const result = await run({
          question: payload.question,
          documentIds,
          documentId: documentIds[0],
          conversationId,
        })
        if (!result.conversationId) return
        if (result.interrupted) {
          if (!conversationId || result.created) {
            router.push(`/app/c/${result.conversationId}`)
          }
          return
        }
        if (!conversationId || result.created) {
          router.push(`/app/c/${result.conversationId}`)
        } else {
          resetLive()
        }
      } catch {
        // useAguiRun sets error; toast effect handles it.
      }
    },
    [conversationId, resetLive, router, run]
  )

  const approve = useCallback(
    async (approved: boolean) => {
      try {
        const result = await resolveApproval(approved)
        if (!result?.conversationId) return
        if (!conversationId) {
          router.push(`/app/c/${result.conversationId}`)
        } else {
          resetLive()
        }
      } catch {
        // useAguiRun sets error; toast effect handles it.
      }
    },
    [conversationId, resetLive, resolveApproval, router]
  )

  const askSuggestion = useCallback(
    async (suggestion: SuggestedQuestion, attachedDocuments: Document[]) => {
      const configured = attachedDocuments.filter((d) =>
        Boolean(d.columns_configured_at)
      )
      if (!configured.length) {
        toast.error("Attach at least one configured CSV first.")
        return
      }
      await ask({ question: suggestion.question, documents: configured })
    },
    [ask]
  )

  return { ...agui, ask, approve, askSuggestion }
}
