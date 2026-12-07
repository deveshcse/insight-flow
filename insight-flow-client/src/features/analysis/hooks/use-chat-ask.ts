"use client"

import { useCallback, useEffect, useRef, useState } from "react"
import { useRouter } from "next/navigation"
import { toast } from "sonner"

import { useAguiRun } from "@/features/analysis/hooks/use-agui-run"
import { readLlmPreference } from "@/features/analysis/lib/llm-preference"
import type { SuggestedQuestion } from "@/features/analysis/types"
import { isDocumentAskReady } from "@/features/documents/lib/document-readiness"
import type { Document } from "@/features/documents/types"

type AskPayload = {
  question: string
  documents: Document[]
  provider?: string
  model?: string
}

type UseChatAskOptions = {
  shareToken?: string | null
}

/** Ask / HITL resume wiring on top of useAguiRun. */
export function useChatAsk(
  conversationId: string | null,
  options: UseChatAskOptions = {}
) {
  const shareToken = options.shareToken || null
  const router = useRouter()
  const agui = useAguiRun()
  const { run, resolveApproval, resetLive, error, clearError, pendingApproval } =
    agui
  const pendingApprovalRef = useRef(pendingApproval)
  const lastAskRef = useRef<AskPayload | null>(null)
  const [retryPayload, setRetryPayload] = useState<AskPayload | null>(null)

  useEffect(() => {
    pendingApprovalRef.current = pendingApproval
  }, [pendingApproval])

  useEffect(() => {
    const pending = pendingApprovalRef.current
    if (
      pending &&
      (!conversationId || pending.conversationId === conversationId)
    ) {
      return
    }
    resetLive()
    setRetryPayload(null)
    lastAskRef.current = null
  }, [conversationId, resetLive])

  useEffect(() => {
    if (!error) return
    toast.error(error)
    if (lastAskRef.current) setRetryPayload(lastAskRef.current)
  }, [error])

  const ask = useCallback(
    async (payload: AskPayload) => {
      lastAskRef.current = {
        question: payload.question,
        documents: payload.documents,
      }
      setRetryPayload(null)
      clearError()
      try {
        const documentIds = payload.documents.map((d) => d.id)
        const preferred = readLlmPreference()
        const result = await run({
          question: payload.question,
          documentIds,
          documentId: documentIds[0],
          conversationId,
          llmProvider: payload.provider || preferred?.provider,
          llmModel: payload.model || preferred?.model,
          shareToken,
        })
        if (!result.conversationId) return
        if (shareToken) {
          if (!result.interrupted) resetLive()
          return
        }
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
        if (lastAskRef.current) setRetryPayload(lastAskRef.current)
      }
    },
    [clearError, conversationId, resetLive, router, run, shareToken]
  )

  const retryAsk = useCallback(async () => {
    const payload = retryPayload || lastAskRef.current
    if (!payload) return
    const preferred = readLlmPreference()
    await ask({
      question: payload.question,
      documents: payload.documents,
      provider: preferred?.provider,
      model: preferred?.model,
    })
  }, [ask, retryPayload])

  const dismissRetry = useCallback(() => {
    setRetryPayload(null)
    clearError()
  }, [clearError])

  const approve = useCallback(
    async (approved: boolean) => {
      try {
        const result = await resolveApproval(approved)
        if (!result?.conversationId) return
        if (shareToken) {
          resetLive()
          return
        }
        if (!conversationId) {
          router.push(`/app/c/${result.conversationId}`)
        } else {
          resetLive()
        }
      } catch {
        // useAguiRun sets error; toast effect handles it.
      }
    },
    [conversationId, resetLive, resolveApproval, router, shareToken]
  )

  const askSuggestion = useCallback(
    async (suggestion: SuggestedQuestion, attachedDocuments: Document[]) => {
      const ready = attachedDocuments.filter(isDocumentAskReady)
      if (!ready.length) {
        toast.error("Attach at least one ready CSV or PDF first.")
        return
      }
      const preferred = readLlmPreference()
      await ask({
        question: suggestion.question,
        documents: ready,
        provider: preferred?.provider,
        model: preferred?.model,
      })
    },
    [ask]
  )

  return {
    ...agui,
    ask,
    approve,
    askSuggestion,
    retryAsk,
    dismissRetry,
    canRetry: Boolean(retryPayload) && !agui.isRunning,
    retryQuestion: retryPayload?.question ?? null,
  }
}
