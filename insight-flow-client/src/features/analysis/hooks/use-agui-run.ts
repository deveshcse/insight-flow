"use client"

import { useCallback, useRef, useState } from "react"
import { HttpAgent } from "@ag-ui/client"
import { useQueryClient } from "@tanstack/react-query"
import { v4 as uuidv4 } from "uuid"

import { env } from "@/config/env"
import { analysisKeys } from "@/features/analysis/api/query-keys"
import { parseCharts } from "@/features/analysis/lib/chart-spec"
import { useAuthStore } from "@/features/auth/store"
import type { ChartSpec, ChatMessage, LiveStep } from "@/features/analysis/types"

type RunArgs = {
  question: string
  documentId: string
  conversationId?: string | null
}

type RunResult = {
  conversationId: string
  created: boolean
  charts: ChartSpec[]
}

export function useAguiRun() {
  const queryClient = useQueryClient()
  const [isRunning, setIsRunning] = useState(false)
  const [liveMessages, setLiveMessages] = useState<ChatMessage[]>([])
  const [liveSteps, setLiveSteps] = useState<LiveStep[]>([])
  const [liveCharts, setLiveCharts] = useState<ChartSpec[]>([])
  const [streamingText, setStreamingText] = useState("")
  const [error, setError] = useState<string | null>(null)
  const agentRef = useRef<HttpAgent | null>(null)
  const assistantIdRef = useRef<string | null>(null)
  const chartsRef = useRef<ChartSpec[]>([])
  const resultRef = useRef<RunResult | null>(null)

  const resetLive = useCallback(() => {
    setLiveMessages([])
    setLiveSteps([])
    setLiveCharts([])
    setStreamingText("")
    setError(null)
    assistantIdRef.current = null
    chartsRef.current = []
    resultRef.current = null
  }, [])

  const run = useCallback(
    async ({
      question,
      documentId,
      conversationId,
    }: RunArgs): Promise<RunResult> => {
      const token = useAuthStore.getState().accessToken
      if (!token) {
        throw new Error("Not authenticated")
      }

      setIsRunning(true)
      setError(null)
      setLiveSteps([])
      setLiveCharts([])
      setStreamingText("")
      assistantIdRef.current = null
      chartsRef.current = []
      resultRef.current = {
        conversationId: conversationId || "",
        created: !conversationId,
        charts: [],
      }

      const userMessage: ChatMessage = {
        id: uuidv4(),
        role: "user",
        content: question,
      }
      setLiveMessages([userMessage])

      const threadId = conversationId || uuidv4()
      const runId = uuidv4()

      const agent = new HttpAgent({
        url: `${env.NEXT_PUBLIC_API_URL}/analysis/agui`,
        headers: {
          Authorization: `Bearer ${token}`,
        },
        threadId,
      })
      agent.setMessages([
        {
          id: userMessage.id,
          role: "user",
          content: question,
        },
      ])
      agentRef.current = agent

      try {
        const runResult = await agent.runAgent(
          {
            runId,
            forwardedProps: {
              document_id: documentId,
              conversation_id: conversationId || null,
            },
          },
          {
            onStepStartedEvent: ({ event }) => {
              const name = event.stepName
              setLiveSteps((prev) => [
                ...prev.filter((s) => s.name !== name),
                { name, status: "running" },
              ])
            },
            onStepFinishedEvent: ({ event }) => {
              const name = event.stepName
              const detail =
                (event.metadata as { detail?: string } | undefined)?.detail ||
                undefined
              setLiveSteps((prev) =>
                prev.map((s) =>
                  s.name === name
                    ? { ...s, status: "completed", detail: detail || s.detail }
                    : s
                )
              )
            },
            onCustomEvent: ({ event }) => {
              if (event.name !== "charts") return
              const value = event.value as { charts?: unknown } | unknown
              const charts = parseCharts(
                value && typeof value === "object" && "charts" in (value as object)
                  ? (value as { charts: unknown }).charts
                  : value
              )
              chartsRef.current = charts
              setLiveCharts(charts)
            },
            onTextMessageStartEvent: ({ event }) => {
              assistantIdRef.current = event.messageId
              setStreamingText("")
            },
            onTextMessageContentEvent: ({ textMessageBuffer }) => {
              setStreamingText(textMessageBuffer)
            },
            onTextMessageEndEvent: ({ event, textMessageBuffer }) => {
              const id = event.messageId || assistantIdRef.current || uuidv4()
              setLiveMessages((prev) => [
                ...prev,
                {
                  id,
                  role: "assistant",
                  content: textMessageBuffer,
                  charts: chartsRef.current,
                },
              ])
              setStreamingText("")
            },
            onRunFinishedEvent: (params) => {
              if (params.outcome !== "success") return
              const nested = (params.result || {}) as {
                conversation_id?: string
                created?: boolean
                charts?: unknown
              }
              const charts = parseCharts(nested.charts)
              if (charts.length) {
                chartsRef.current = charts
                setLiveCharts(charts)
                setLiveMessages((prev) => {
                  const next = [...prev]
                  for (let i = next.length - 1; i >= 0; i -= 1) {
                    if (next[i].role === "assistant") {
                      next[i] = { ...next[i], charts }
                      break
                    }
                  }
                  return next
                })
              }
              resultRef.current = {
                conversationId:
                  nested.conversation_id ||
                  resultRef.current?.conversationId ||
                  "",
                created:
                  typeof nested.created === "boolean"
                    ? nested.created
                    : Boolean(resultRef.current?.created),
                charts: chartsRef.current,
              }
            },
            onRunErrorEvent: ({ event }) => {
              setError(event.message || "Analysis failed")
            },
            onRunFailed: ({ error: runError }) => {
              setError(runError.message || "Analysis failed")
            },
          }
        )

        const nested = (runResult.result || {}) as {
          conversation_id?: string
          created?: boolean
          charts?: unknown
        }
        if (nested.conversation_id || nested.charts) {
          const charts = parseCharts(nested.charts)
          resultRef.current = {
            conversationId:
              nested.conversation_id || resultRef.current?.conversationId || "",
            created:
              typeof nested.created === "boolean"
                ? nested.created
                : Boolean(resultRef.current?.created),
            charts: charts.length ? charts : chartsRef.current,
          }
        }

        const final = resultRef.current
        if (!final?.conversationId) {
          throw new Error("No conversation id returned from agent run")
        }

        await queryClient.invalidateQueries({
          queryKey: analysisKeys.conversations(),
        })
        await queryClient.invalidateQueries({
          queryKey: analysisKeys.conversation(final.conversationId),
        })

        return final
      } finally {
        setIsRunning(false)
        agentRef.current = null
      }
    },
    [queryClient]
  )

  const abort = useCallback(() => {
    agentRef.current?.abortRun()
  }, [])

  return {
    run,
    abort,
    resetLive,
    isRunning,
    liveMessages,
    liveSteps,
    liveCharts,
    streamingText,
    error,
    setLiveMessages,
  }
}
