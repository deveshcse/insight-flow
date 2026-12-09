import { v4 as uuidv4 } from "uuid"

import { parseCharts } from "@/features/analysis/lib/chart-spec"
import { sourceDocumentFromMeta } from "@/features/analysis/lib/source-document"
import type { HitlApproval } from "@/features/analysis/types"

import { parseSuggestedQuestion } from "./helpers"
import type { SubscriberDeps } from "./types"

/** Text streaming + RunStarted / RunFinished / RunError handlers. */
export function createLifecycleHandlers(deps: SubscriberDeps) {
  const {
    markApprovalStep,
    syncLiveMessages,
    setStatusLabel,
    setLiveCharts,
    setLiveNextQuestion,
    setStreamingText,
    setError,
    setPendingApproval,
    pendingApprovalRef,
    assistantIdRef,
    chartsRef,
    nextQuestionRef,
    liveMessagesRef,
    resultRef,
    runErrorRef,
  } = deps

  return {
    onRunStartedEvent: () => {
      setStatusLabel("Agents connected…")
    },
    onTextMessageStartEvent: ({
      event,
    }: {
      event: { messageId: string }
    }) => {
      assistantIdRef.current = event.messageId
      setStreamingText("")
      setStatusLabel("Streaming answer…")
    },
    onTextMessageContentEvent: ({
      textMessageBuffer,
    }: {
      textMessageBuffer: string
    }) => {
      setStreamingText(textMessageBuffer)
    },
    onTextMessageEndEvent: ({
      event,
      textMessageBuffer,
    }: {
      event: { messageId?: string }
      textMessageBuffer: string
    }) => {
      const id = event.messageId || assistantIdRef.current || uuidv4()
      syncLiveMessages([
        ...liveMessagesRef.current,
        {
          id,
          role: "assistant" as const,
          content: textMessageBuffer,
          charts: chartsRef.current,
          nextQuestion: nextQuestionRef.current,
        },
      ])
      setStreamingText("")
    },
    onRunFinishedEvent: (params: {
      outcome: string
      result?: unknown
      interrupts?: Array<{
        id: string
        reason: string
        message?: string | null
        metadata?: Record<string, unknown> | null
      }>
    }) => {
      if (params.outcome === "interrupt") {
        const nested = (params.result || {}) as {
          conversation_id?: string
          document_ids?: string[]
        }
        const first = params.interrupts?.[0]
        if (first && !pendingApprovalRef.current) {
          const approval: HitlApproval = {
            interruptId: first.id,
            reason: first.reason || "approval_required",
            message: first.message,
            metadata: first.metadata || null,
            conversationId: String(nested.conversation_id || ""),
            documentIds: Array.isArray(nested.document_ids)
              ? nested.document_ids.map(String)
              : [],
          }
          pendingApprovalRef.current = approval
          setPendingApproval(approval)
          markApprovalStep(
            first.message || "Approval required before analysis continues"
          )
        }
        return
      }
      if (params.outcome !== "success") return
      const nested = (params.result || {}) as {
        conversation_id?: string
        created?: boolean
        charts?: unknown
        next_question?: unknown
        explorer_code?: unknown
        document_id?: unknown
        filename?: unknown
        used_documents?: unknown
      }
      const charts = parseCharts(nested.charts)
      const followUp =
        parseSuggestedQuestion(nested.next_question) ||
        nextQuestionRef.current
      const explorerCode =
        typeof nested.explorer_code === "string"
          ? nested.explorer_code.trim()
          : ""
      const source = sourceDocumentFromMeta({
        document_id: nested.document_id,
        filename: nested.filename,
        used_documents: nested.used_documents,
      })
      if (followUp) {
        nextQuestionRef.current = followUp
        setLiveNextQuestion(followUp)
      }
      if (
        charts.length ||
        followUp ||
        explorerCode ||
        source.documentId ||
        source.documentName
      ) {
        if (charts.length) {
          chartsRef.current = charts
          setLiveCharts(charts)
        }
        const next = [...liveMessagesRef.current]
        for (let i = next.length - 1; i >= 0; i -= 1) {
          if (next[i].role === "assistant") {
            next[i] = {
              ...next[i],
              charts: charts.length ? charts : next[i].charts,
              nextQuestion: followUp ?? next[i].nextQuestion,
              toolCode: explorerCode || next[i].toolCode || null,
              sourceDocumentId:
                source.documentId || next[i].sourceDocumentId || null,
              sourceDocumentName:
                source.documentName || next[i].sourceDocumentName || null,
            }
            break
          }
        }
        syncLiveMessages(next)
      }
      resultRef.current = {
        conversationId:
          nested.conversation_id || resultRef.current?.conversationId || "",
        created:
          typeof nested.created === "boolean"
            ? nested.created
            : Boolean(resultRef.current?.created),
        charts: chartsRef.current,
      }
      setStatusLabel(null)
    },
    onRunErrorEvent: ({ event }: { event: { message?: string } }) => {
      const message = event.message || "Analysis failed"
      runErrorRef.current = message
      setError(message)
      setStatusLabel(null)
    },
    onRunFailed: ({ error: runError }: { error: { message?: string } }) => {
      const message = runError.message || "Analysis failed"
      runErrorRef.current = message
      setError(message)
      setStatusLabel(null)
    },
  }
}
