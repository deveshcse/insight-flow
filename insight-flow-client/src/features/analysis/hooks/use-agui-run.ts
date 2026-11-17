"use client"

import { useCallback, useRef, useState } from "react"
import { HttpAgent } from "@ag-ui/client"
import { useQueryClient } from "@tanstack/react-query"
import { v4 as uuidv4 } from "uuid"

import { env } from "@/config/env"
import { analysisKeys } from "@/features/analysis/api/query-keys"
import { parseCharts } from "@/features/analysis/lib/chart-spec"
import { ensureAccessToken } from "@/features/auth/lib/refresh-access-token"
import type {
  ChartSpec,
  ChatMessage,
  Conversation,
  ConversationDetail,
  ConversationMessage,
  LiveStep,
  LiveToolCall,
  SuggestedQuestion,
} from "@/features/analysis/types"

type RunArgs = {
  question: string
  documentId?: string
  documentIds: string[]
  conversationId?: string | null
}

type RunResult = {
  conversationId: string
  created: boolean
  charts: ChartSpec[]
  documentIds?: string[]
}

const STEP_TITLES: Record<string, string> = {
  discovery: "Discovery",
  planner: "Planner",
  csv_explorer: "CSV Explorer",
  synthesizer: "Synthesizer",
}

const STEP_ACTIONS: Record<string, string> = {
  discovery: "Inspecting dataset schema and profile",
  planner: "Planning how to answer the question",
  csv_explorer: "Writing and running pandas analysis",
  synthesizer: "Writing the final answer",
}

function stepTitle(name: string) {
  return STEP_TITLES[name] || name
}

function formatAguiError(error: unknown): string {
  if (error instanceof TypeError) {
    const message = error.message || ""
    if (/failed to fetch|networkerror|load failed/i.test(message)) {
      return "Could not reach the API. Check that the server is running and try again."
    }
  }
  if (error instanceof Error) {
    const message = error.message.trim()
    if (!message) return "Analysis failed. Please try again."
    if (/failed to fetch|networkerror|load failed|getaddrinfo/i.test(message)) {
      return "Could not reach the API. Check that the server is running and try again."
    }
    if (/503|unavailable|database/i.test(message)) {
      return message
    }
    return message
  }
  return "Analysis failed. Please try again."
}

function stepAction(name: string) {
  return STEP_ACTIONS[name] || name
}

function stepStatusLabel(name: string) {
  return `${stepTitle(name)} · ${stepAction(name)}`
}

function toConversationMessage(
  message: ChatMessage
): ConversationMessage {
  const meta: Record<string, unknown> = {}
  if (message.charts?.length) meta.charts = message.charts
  if (message.nextQuestion) meta.next_question = message.nextQuestion
  return {
    id: message.id,
    role: message.role,
    content: message.content,
    meta: Object.keys(meta).length ? meta : null,
    created_at: new Date().toISOString(),
  }
}

function parseSuggestedQuestion(value: unknown): SuggestedQuestion | null {
  if (!value || typeof value !== "object") return null
  const raw = value as Record<string, unknown>
  const question = String(raw.question || "").trim()
  if (!question) return null
  const label = String(raw.label || "").trim() || question.slice(0, 40)
  return { label, question }
}

export function useAguiRun() {
  const queryClient = useQueryClient()
  const [isRunning, setIsRunning] = useState(false)
  const [liveMessages, setLiveMessages] = useState<ChatMessage[]>([])
  const [liveSteps, setLiveSteps] = useState<LiveStep[]>([])
  const [liveTools, setLiveTools] = useState<LiveToolCall[]>([])
  const [liveCharts, setLiveCharts] = useState<ChartSpec[]>([])
  const [liveNextQuestion, setLiveNextQuestion] =
    useState<SuggestedQuestion | null>(null)
  const [streamingText, setStreamingText] = useState("")
  const [statusLabel, setStatusLabel] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  const agentRef = useRef<HttpAgent | null>(null)
  const assistantIdRef = useRef<string | null>(null)
  const chartsRef = useRef<ChartSpec[]>([])
  const nextQuestionRef = useRef<SuggestedQuestion | null>(null)
  const resultRef = useRef<RunResult | null>(null)
  const toolArgsRef = useRef<Record<string, string>>({})
  const liveMessagesRef = useRef<ChatMessage[]>([])

  const syncLiveMessages = useCallback((messages: ChatMessage[]) => {
    liveMessagesRef.current = messages
    setLiveMessages(messages)
  }, [])

  const resetLive = useCallback(() => {
    liveMessagesRef.current = []
    setLiveMessages([])
    setLiveSteps([])
    setLiveTools([])
    setLiveCharts([])
    setLiveNextQuestion(null)
    setStreamingText("")
    setStatusLabel(null)
    setError(null)
    assistantIdRef.current = null
    chartsRef.current = []
    nextQuestionRef.current = null
    toolArgsRef.current = {}
    resultRef.current = null
  }, [])

  const seedConversationCache = useCallback(
    (final: RunResult, documentIds: string[]) => {
      const currentLive = liveMessagesRef.current
      const user = currentLive.find((m) => m.role === "user")
      const reply = [...currentLive].reverse().find((m) => m.role === "assistant")
      if (!user || !reply) return

      const primaryId = documentIds[0] || ""
      const now = new Date().toISOString()
      const title =
        user.content.length > 80
          ? `${user.content.slice(0, 77)}...`
          : user.content
      const seededMessages = [
        toConversationMessage(user),
        toConversationMessage({
          ...reply,
          charts: reply.charts?.length ? reply.charts : chartsRef.current,
          nextQuestion: reply.nextQuestion ?? nextQuestionRef.current,
        }),
      ]

      queryClient.setQueryData<ConversationDetail>(
        analysisKeys.conversation(final.conversationId),
        (prev) => {
          if (!prev) {
            return {
              id: final.conversationId,
              document_id: primaryId,
              title,
              thread_id: final.conversationId,
              created_at: now,
              updated_at: now,
              documents: documentIds.map((id) => ({
                id,
                filename: id,
              })),
              messages: seededMessages,
            }
          }
          const existingIds = new Set(prev.messages.map((m) => m.id))
          const appended = seededMessages.filter((m) => !existingIds.has(m.id))
          // Also match by content if ids differ after persist.
          if (!appended.length) {
            return {
              ...prev,
              document_id: primaryId || prev.document_id,
              updated_at: now,
            }
          }
          return {
            ...prev,
            document_id: primaryId || prev.document_id,
            updated_at: now,
            messages: [...prev.messages, ...appended],
          }
        }
      )

      queryClient.setQueryData<Conversation[]>(
        analysisKeys.conversations(),
        (prev) => {
          const list = prev ? [...prev] : []
          const idx = list.findIndex((c) => c.id === final.conversationId)
          const entry: Conversation = {
            id: final.conversationId,
            document_id: primaryId,
            title,
            thread_id: final.conversationId,
            created_at: now,
            updated_at: now,
          }
          if (idx >= 0) {
            const merged = {
              ...list[idx],
              ...entry,
              title: list[idx].title || title,
            }
            list.splice(idx, 1)
            return [merged, ...list]
          }
          return [entry, ...list]
        }
      )
    },
    [queryClient]
  )

  const run = useCallback(
    async ({
      question,
      documentId,
      documentIds,
      conversationId,
    }: RunArgs): Promise<RunResult> => {
      // AG-UI uses HttpAgent (not apiClient), so refresh proactively before SSE.
      const token = await ensureAccessToken()
      if (!token) {
        throw new Error("Not authenticated")
      }

      const ids = [
        ...documentIds,
        ...(documentId && !documentIds.includes(documentId) ? [documentId] : []),
      ]
      if (!ids.length) {
        throw new Error("Select at least one CSV document")
      }

      setIsRunning(true)
      setError(null)
      setLiveTools([])
      setLiveCharts([])
      setLiveNextQuestion(null)
      setStreamingText("")
      setStatusLabel("Connecting to agents…")
      // Only reveal agents as STEP_STARTED arrives over SSE — do not seed the
      // full pipeline as pending (that looked like everything was running).
      setLiveSteps([])
      assistantIdRef.current = null
      chartsRef.current = []
      nextQuestionRef.current = null
      toolArgsRef.current = {}
      resultRef.current = {
        conversationId: conversationId || "",
        created: !conversationId,
        charts: [],
        documentIds: ids,
      }

      const userMessage: ChatMessage = {
        id: uuidv4(),
        role: "user",
        content: question,
      }
      syncLiveMessages([userMessage])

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
              document_id: ids[0],
              document_ids: ids,
              conversation_id: conversationId || null,
            },
          },
          {
            onRunStartedEvent: () => {
              setStatusLabel("Agents connected…")
            },
            onStepStartedEvent: ({ event }) => {
              const name = event.stepName
              setStatusLabel(stepStatusLabel(name))
              setLiveSteps((prev) => {
                const withoutFuture = prev.filter(
                  (s) =>
                    s.name !== name &&
                    s.name !== "bootstrap" &&
                    s.status !== "pending"
                )
                const exists = withoutFuture.some((s) => s.name === name)
                if (exists) {
                  return withoutFuture.map((s) =>
                    s.name === name
                      ? {
                          ...s,
                          status: "running",
                          detail: stepAction(name),
                        }
                      : s.status === "running"
                        ? { ...s, status: "completed" }
                        : s
                  )
                }
                return [
                  ...withoutFuture.map((s) =>
                    s.status === "running"
                      ? { ...s, status: "completed" as const }
                      : s
                  ),
                  {
                    name,
                    status: "running" as const,
                    detail: stepAction(name),
                  },
                ]
              })
            },
            onStepFinishedEvent: ({ event }) => {
              const name = event.stepName
              const meta = event.metadata as
                | { detail?: string; status?: string }
                | undefined
              const detail = meta?.detail || stepAction(name)
              const failed = meta?.status === "failed"
              setLiveSteps((prev) => {
                const exists = prev.some((s) => s.name === name)
                if (!exists) {
                  return [
                    ...prev,
                    {
                      name,
                      status: failed ? "failed" : "completed",
                      detail,
                    },
                  ]
                }
                return prev.map((s) =>
                  s.name === name
                    ? {
                        ...s,
                        status: failed ? "failed" : "completed",
                        detail,
                      }
                    : s
                )
              })
            },
            onToolCallStartEvent: ({ event }) => {
              toolArgsRef.current[event.toolCallId] = ""
              setLiveTools((prev) => [
                ...prev.filter((t) => t.id !== event.toolCallId),
                {
                  id: event.toolCallId,
                  name: event.toolCallName,
                  args: "",
                  status: "running",
                },
              ])
              setStatusLabel(`CSV Explorer · Running ${event.toolCallName}…`)
            },
            onToolCallArgsEvent: ({ event }) => {
              const next = `${toolArgsRef.current[event.toolCallId] || ""}${event.delta}`
              toolArgsRef.current[event.toolCallId] = next
              setLiveTools((prev) =>
                prev.map((t) =>
                  t.id === event.toolCallId ? { ...t, args: next } : t
                )
              )
            },
            onToolCallEndEvent: ({ event }) => {
              setLiveTools((prev) =>
                prev.map((t) =>
                  t.id === event.toolCallId ? { ...t, status: "completed" } : t
                )
              )
            },
            onCustomEvent: ({ event }) => {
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
            onTextMessageStartEvent: ({ event }) => {
              assistantIdRef.current = event.messageId
              setStreamingText("")
              setStatusLabel("Streaming answer…")
            },
            onTextMessageContentEvent: ({ textMessageBuffer }) => {
              setStreamingText(textMessageBuffer)
            },
            onTextMessageEndEvent: ({ event, textMessageBuffer }) => {
              const id = event.messageId || assistantIdRef.current || uuidv4()
              const next = [
                ...liveMessagesRef.current,
                {
                  id,
                  role: "assistant" as const,
                  content: textMessageBuffer,
                  charts: chartsRef.current,
                  nextQuestion: nextQuestionRef.current,
                },
              ]
              syncLiveMessages(next)
              setStreamingText("")
            },
            onRunFinishedEvent: (params) => {
              if (params.outcome !== "success") return
              const nested = (params.result || {}) as {
                conversation_id?: string
                created?: boolean
                charts?: unknown
                next_question?: unknown
              }
              const charts = parseCharts(nested.charts)
              const followUp =
                parseSuggestedQuestion(nested.next_question) ||
                nextQuestionRef.current
              if (followUp) {
                nextQuestionRef.current = followUp
                setLiveNextQuestion(followUp)
              }
              if (charts.length || followUp) {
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
                    }
                    break
                  }
                }
                syncLiveMessages(next)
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
              setStatusLabel(null)
            },
            onRunErrorEvent: ({ event }) => {
              setError(event.message || "Analysis failed")
              setStatusLabel(null)
            },
            onRunFailed: ({ error: runError }) => {
              setError(runError.message || "Analysis failed")
              setStatusLabel(null)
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

        seedConversationCache(final, ids)
        void queryClient.invalidateQueries({
          queryKey: analysisKeys.conversations(),
          refetchType: "active",
        })

        return final
      } catch (err) {
        const message = formatAguiError(err)
        setError(message)
        setStatusLabel(null)
        setLiveSteps((prev) =>
          prev.map((step) =>
            step.status === "running"
              ? { ...step, status: "failed", detail: message }
              : step
          )
        )
        throw new Error(message)
      } finally {
        setIsRunning(false)
        setStatusLabel(null)
        agentRef.current = null
      }
    },
    [queryClient, seedConversationCache, syncLiveMessages]
  )

  const abort = useCallback(() => {
    agentRef.current?.abortRun()
    setIsRunning(false)
    setStatusLabel(null)
  }, [])

  return {
    run,
    abort,
    resetLive,
    isRunning,
    liveMessages,
    liveSteps,
    liveTools,
    liveCharts,
    liveNextQuestion,
    streamingText,
    statusLabel,
    error,
  }
}
