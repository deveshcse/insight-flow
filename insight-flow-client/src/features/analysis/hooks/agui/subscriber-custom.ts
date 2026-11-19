import { parseCharts } from "@/features/analysis/lib/chart-spec"
import type { HitlApproval } from "@/features/analysis/types"

import { parseSuggestedQuestion, stepTitle } from "./helpers"
import type { SubscriberDeps } from "./types"

/** CustomEvent AG-UI handlers (run_meta, step_progress, HITL, charts, suggestions). */
export function createCustomEventHandler(deps: SubscriberDeps) {
  const {
    markApprovalStep,
    setStatusLabel,
    setLiveSteps,
    setLiveCharts,
    setLiveNextQuestion,
    setPendingApproval,
    pendingApprovalRef,
    chartsRef,
    nextQuestionRef,
    resultRef,
  } = deps

  return {
    onCustomEvent: ({
      event,
    }: {
      event: { name: string; value: unknown }
    }) => {
      if (event.name === "run_meta") {
        const value = (event.value || {}) as {
          conversation_id?: string
          created?: boolean
          document_ids?: string[]
        }
        const conversationId = String(value.conversation_id || "").trim()
        if (conversationId) {
          resultRef.current = {
            conversationId,
            created:
              typeof value.created === "boolean"
                ? value.created
                : Boolean(resultRef.current?.created),
            charts: resultRef.current?.charts || [],
            documentIds: Array.isArray(value.document_ids)
              ? value.document_ids.map(String)
              : resultRef.current?.documentIds,
          }
        }
        return
      }
      if (event.name === "step_progress") {
        const value = (event.value || {}) as {
          step?: string
          detail?: string
        }
        const step = String(value.step || "")
        const detail = String(value.detail || "").trim()
        if (!step || !detail) return
        setStatusLabel(`${stepTitle(step)} · ${detail}`)
        setLiveSteps((prev) => {
          const exists = prev.some((s) => s.name === step)
          if (!exists) {
            return [
              ...prev.map((s) =>
                s.status === "running"
                  ? { ...s, status: "completed" as const }
                  : s
              ),
              { name: step, status: "running" as const, detail },
            ]
          }
          return prev.map((s) =>
            s.name === step &&
            (s.status === "running" || s.status === "awaiting_approval")
              ? { ...s, detail }
              : s
          )
        })
        return
      }
      if (event.name === "hitl_approval") {
        const value = (event.value || {}) as {
          interrupts?: Array<{
            id?: string
            reason?: string
            message?: string
            metadata?: Record<string, unknown>
          }>
          conversation_id?: string
          document_ids?: string[]
        }
        const first = value.interrupts?.[0]
        if (first?.id) {
          const approval: HitlApproval = {
            interruptId: first.id,
            reason: first.reason || "approval_required",
            message: first.message,
            metadata: first.metadata || null,
            conversationId: String(value.conversation_id || ""),
            documentIds: Array.isArray(value.document_ids)
              ? value.document_ids.map(String)
              : [],
          }
          pendingApprovalRef.current = approval
          setPendingApproval(approval)
          markApprovalStep(
            first.message || "Approval required before analysis continues"
          )
          if (approval.conversationId) {
            resultRef.current = {
              conversationId: approval.conversationId,
              created: Boolean(resultRef.current?.created),
              charts: [],
              documentIds: approval.documentIds,
            }
          }
        }
        return
      }
      if (event.name === "charts") {
        const value = event.value as { charts?: unknown } | unknown
        const charts = parseCharts(
          value &&
            typeof value === "object" &&
            "charts" in (value as object)
            ? (value as { charts: unknown }).charts
            : value
        )
        chartsRef.current = charts
        setLiveCharts(charts)
        return
      }
      if (event.name === "suggestions") {
        const value = event.value as {
          suggestions?: unknown
          next_question?: unknown
        }
        const list = Array.isArray(value?.suggestions)
          ? value.suggestions
          : []
        const parsed =
          parseSuggestedQuestion(list[0]) ||
          parseSuggestedQuestion(value?.next_question)
        nextQuestionRef.current = parsed
        setLiveNextQuestion(parsed)
      }
    },
  }
}
