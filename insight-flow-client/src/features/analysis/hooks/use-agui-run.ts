"use client"

import {
  useCallback,
  useRef,
  useState,
  type Dispatch,
  type MutableRefObject,
  type SetStateAction,
} from "react"
import { buildResumeArray, HttpAgent } from "@ag-ui/client"
import { useQueryClient } from "@tanstack/react-query"
import { v4 as uuidv4 } from "uuid"

import { env } from "@/config/env"
import { analysisKeys } from "@/features/analysis/api/query-keys"
import { parseCharts } from "@/features/analysis/lib/chart-spec"
import { readLlmPreference } from "@/features/analysis/lib/llm-preference"
import { ensureAccessToken } from "@/features/auth/lib/refresh-access-token"
import type {
  ChartSpec,
  ChatMessage,
  Conversation,
  ConversationDetail,
  ConversationMessage,
  HitlApproval,
  LiveStep,
  LiveToolCall,
  SuggestedQuestion,
} from "@/features/analysis/types"

type RunArgs = {
  question: string
  documentId?: string
  documentIds: string[]
  conversationId?: string | null
  llmProvider?: string | null
  llmModel?: string | null
}

type RunResult = {
  conversationId: string
  created: boolean
  charts: ChartSpec[]
  documentIds?: string[]
  interrupted?: boolean
}

const STEP_TITLES: Record<string, string> = {
  data_prep: "Data prep",
  discovery: "Discovery",
  planner: "Planner",
  approval_gate: "Approval",
  csv_explorer: "CSV Explorer",
  critic: "Critic",
  synthesizer: "Synthesizer",
}

const STEP_ACTIONS: Record<string, string> = {
  data_prep: "Loading CSVs and running STEP 0 data quality",
  discovery: "Publishing schema from the STEP 0 profile",
  planner: "Planning how to answer the question",
  approval_gate: "Checking whether human approval is required",
  csv_explorer: "Writing and running pandas analysis",
  critic: "Verifying the analysis against the question",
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
  const [pendingApproval, setPendingApproval] = useState<HitlApproval | null>(
    null
  )
  const [isResuming, setIsResuming] = useState(false)
  const agentRef = useRef<HttpAgent | null>(null)
  const assistantIdRef = useRef<string | null>(null)
  const chartsRef = useRef<ChartSpec[]>([])
  const nextQuestionRef = useRef<SuggestedQuestion | null>(null)
  const resultRef = useRef<RunResult | null>(null)
  const runErrorRef = useRef<string | null>(null)
  const toolArgsRef = useRef<Record<string, string>>({})
  const liveMessagesRef = useRef<ChatMessage[]>([])
  const pendingApprovalRef = useRef<HitlApproval | null>(null)
  const questionRef = useRef("")
  const documentIdsRef = useRef<string[]>([])
  const llmProviderRef = useRef<string | null>(null)
  const llmModelRef = useRef<string | null>(null)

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
    setPendingApproval(null)
    pendingApprovalRef.current = null
    setIsResuming(false)
    assistantIdRef.current = null
    chartsRef.current = []
    nextQuestionRef.current = null
    toolArgsRef.current = {}
    resultRef.current = null
    runErrorRef.current = null
    questionRef.current = ""
    documentIdsRef.current = []
  }, [])

  const markApprovalStep = useCallback((detail: string) => {
    setLiveSteps((prev) => {
      const exists = prev.some((s) => s.name === "approval_gate")
      if (!exists) {
        return [
          ...prev.map((s) =>
            s.status === "running" ? { ...s, status: "completed" as const } : s
          ),
          {
            name: "approval_gate",
            status: "awaiting_approval" as const,
            detail,
          },
        ]
      }
      return prev.map((s) =>
        s.name === "approval_gate"
          ? { ...s, status: "awaiting_approval" as const, detail }
          : s
      )
    })
    setStatusLabel("Waiting for your approval…")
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
      llmProvider,
      llmModel,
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

      const preferred = readLlmPreference()
      const provider =
        (llmProvider || preferred?.provider || "").trim() || null
      const model = (llmModel || preferred?.model || "").trim() || null

      setIsRunning(true)
      setError(null)
      runErrorRef.current = null
      setPendingApproval(null)
      pendingApprovalRef.current = null
      setIsResuming(false)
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
      questionRef.current = question
      documentIdsRef.current = ids
      llmProviderRef.current = provider
      llmModelRef.current = model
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
              llm_provider: provider,
              llm_model: model,
            },
          },
          buildAguiSubscriber({
            markApprovalStep,
            syncLiveMessages,
            setStatusLabel,
            setLiveSteps,
            setLiveTools,
            setLiveCharts,
            setLiveNextQuestion,
            setStreamingText,
            setError,
            setPendingApproval,
            pendingApprovalRef,
            assistantIdRef,
            chartsRef,
            nextQuestionRef,
            toolArgsRef,
            liveMessagesRef,
            resultRef,
            runErrorRef,
          })
        )

        const nested = (runResult.result || {}) as {
          conversation_id?: string
          created?: boolean
          charts?: unknown
          interrupted?: boolean
        }

        // Interrupt: keep timeline + approval card; do not treat as failure.
        // Ref was cleared to null earlier in this function; cast after await so
        // TS does not keep the narrowed `null` type across the subscriber.
        const hitl = pendingApprovalRef.current as HitlApproval | null
        const interrupted =
          Boolean(hitl) ||
          Boolean(nested.interrupted) ||
          Boolean(agent.pendingInterrupts?.length)
        if (interrupted) {
          const prior = resultRef.current as RunResult | null
          const conversationFromRun =
            nested.conversation_id ||
            hitl?.conversationId ||
            prior?.conversationId ||
            ""
          if (conversationFromRun) {
            const created =
              typeof nested.created === "boolean"
                ? nested.created
                : Boolean(prior?.created)
            resultRef.current = {
              conversationId: conversationFromRun,
              created,
              charts: [],
              documentIds: ids,
            }
            // List entry only — no assistant message until the run resumes.
            const now = new Date().toISOString()
            const title =
              question.length > 80
                ? `${question.slice(0, 77)}...`
                : question
            queryClient.setQueryData<Conversation[]>(
              analysisKeys.conversations(),
              (prev) => {
                const list = prev ? [...prev] : []
                const idx = list.findIndex((c) => c.id === conversationFromRun)
                const entry: Conversation = {
                  id: conversationFromRun,
                  document_id: ids[0] || "",
                  title,
                  thread_id: conversationFromRun,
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
          }
          setIsRunning(false)
          return {
            conversationId: conversationFromRun,
            created: Boolean(resultRef.current?.created),
            charts: [],
            documentIds: ids,
            interrupted: true,
          }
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

        if (runErrorRef.current) {
          throw new Error(runErrorRef.current)
        }

        const final = resultRef.current
        if (!final?.conversationId) {
          throw new Error(
            runErrorRef.current ||
              "Analysis ended without a conversation id. Retry the question."
          )
        }

        seedConversationCache(final, ids)
        void queryClient.invalidateQueries({
          queryKey: analysisKeys.conversations(),
          refetchType: "active",
        })

        return final
      } catch (err) {
        const message =
          runErrorRef.current || formatAguiError(err)
        setError(message)
        setStatusLabel(null)
        setLiveSteps((prev) =>
          prev.map((step) =>
            step.status === "running" || step.status === "awaiting_approval"
              ? { ...step, status: "failed", detail: message }
              : step
          )
        )
        throw new Error(message)
      } finally {
        setIsRunning(false)
        if (!pendingApprovalRef.current) {
          setStatusLabel(null)
        }
        agentRef.current = null
      }
    },
    [
      markApprovalStep,
      queryClient,
      seedConversationCache,
      syncLiveMessages,
    ]
  )

  const resolveApproval = useCallback(
    async (approved: boolean): Promise<RunResult | null> => {
      const pending = pendingApprovalRef.current
      if (!pending) return null

      const token = await ensureAccessToken()
      if (!token) {
        throw new Error("Not authenticated")
      }

      setIsResuming(true)
      setIsRunning(true)
      setError(null)
      runErrorRef.current = null
      setPendingApproval(null)
      pendingApprovalRef.current = null
      setStatusLabel(
        approved ? "Resuming analysis…" : "Cancelling analysis…"
      )
      setLiveSteps((prev) =>
        prev.map((s) =>
          s.name === "approval_gate"
            ? {
                ...s,
                status: "running",
                detail: approved ? "Approved — continuing" : "Cancelling…",
              }
            : s
        )
      )

      const ids = pending.documentIds.length
        ? pending.documentIds
        : documentIdsRef.current
      const conversationId = pending.conversationId
      const question = questionRef.current || " "
      const threadId = conversationId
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
          id: uuidv4(),
          role: "user",
          content: question,
        },
      ])
      agentRef.current = agent

      const resume = buildResumeArray(
        [{ id: pending.interruptId, reason: pending.reason }],
        {
          [pending.interruptId]: approved
            ? { status: "resolved", payload: { approved: true } }
            : { status: "cancelled" },
        }
      )

      try {
        const runResult = await agent.runAgent(
          {
            runId,
            resume,
            forwardedProps: {
              document_id: ids[0],
              document_ids: ids,
              conversation_id: conversationId,
              llm_provider: llmProviderRef.current,
              llm_model: llmModelRef.current,
            },
          },
          buildAguiSubscriber({
            markApprovalStep,
            syncLiveMessages,
            setStatusLabel,
            setLiveSteps,
            setLiveTools,
            setLiveCharts,
            setLiveNextQuestion,
            setStreamingText,
            setError,
            setPendingApproval,
            pendingApprovalRef,
            assistantIdRef,
            chartsRef,
            nextQuestionRef,
            toolArgsRef,
            liveMessagesRef,
            resultRef,
            runErrorRef,
          })
        )

        if (runErrorRef.current) {
          throw new Error(runErrorRef.current)
        }

        const nested = (runResult.result || {}) as {
          conversation_id?: string
          created?: boolean
          charts?: unknown
        }
        if (nested.conversation_id || nested.charts) {
          const charts = parseCharts(nested.charts)
          resultRef.current = {
            conversationId:
              nested.conversation_id || conversationId || "",
            created:
              typeof nested.created === "boolean"
                ? nested.created
                : Boolean(resultRef.current?.created),
            charts: charts.length ? charts : chartsRef.current,
          }
        }

        const final = resultRef.current
        if (final?.conversationId && liveMessagesRef.current.some((m) => m.role === "assistant")) {
          seedConversationCache(final, ids)
        }
        void queryClient.invalidateQueries({
          queryKey: analysisKeys.conversations(),
          refetchType: "active",
        })
        if (conversationId) {
          void queryClient.invalidateQueries({
            queryKey: analysisKeys.conversation(conversationId),
            refetchType: "active",
          })
        }
        return final
      } catch (err) {
        const message = runErrorRef.current || formatAguiError(err)
        setError(message)
        setStatusLabel(null)
        throw new Error(message)
      } finally {
        setIsResuming(false)
        setIsRunning(false)
        setStatusLabel(null)
        agentRef.current = null
      }
    },
    [
      markApprovalStep,
      queryClient,
      seedConversationCache,
      syncLiveMessages,
    ]
  )

  const abort = useCallback(() => {
    agentRef.current?.abortRun()
    setIsRunning(false)
    setIsResuming(false)
    setPendingApproval(null)
    pendingApprovalRef.current = null
    setStatusLabel(null)
    setLiveSteps((prev) =>
      prev.map((step) =>
        step.status === "running" || step.status === "awaiting_approval"
          ? { ...step, status: "failed", detail: "Stopped by user" }
          : step
      )
    )
    const stopped: ChatMessage = {
      id: uuidv4(),
      role: "assistant",
      content: "Stopped. You can ask again anytime.",
    }
    syncLiveMessages([...liveMessagesRef.current, stopped])
  }, [syncLiveMessages])

  const clearError = useCallback(() => {
    setError(null)
  }, [])

  return {
    run,
    resolveApproval,
    abort,
    resetLive,
    clearError,
    isRunning,
    isResuming,
    pendingApproval,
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

type SubscriberDeps = {
  markApprovalStep: (detail: string) => void
  syncLiveMessages: (messages: ChatMessage[]) => void
  setStatusLabel: (value: string | null) => void
  setLiveSteps: Dispatch<SetStateAction<LiveStep[]>>
  setLiveTools: Dispatch<SetStateAction<LiveToolCall[]>>
  setLiveCharts: Dispatch<SetStateAction<ChartSpec[]>>
  setLiveNextQuestion: Dispatch<SetStateAction<SuggestedQuestion | null>>
  setStreamingText: Dispatch<SetStateAction<string>>
  setError: Dispatch<SetStateAction<string | null>>
  setPendingApproval: Dispatch<SetStateAction<HitlApproval | null>>
  pendingApprovalRef: MutableRefObject<HitlApproval | null>
  assistantIdRef: MutableRefObject<string | null>
  chartsRef: MutableRefObject<ChartSpec[]>
  nextQuestionRef: MutableRefObject<SuggestedQuestion | null>
  toolArgsRef: MutableRefObject<Record<string, string>>
  liveMessagesRef: MutableRefObject<ChatMessage[]>
  resultRef: MutableRefObject<RunResult | null>
  runErrorRef: MutableRefObject<string | null>
}

function buildAguiSubscriber(deps: SubscriberDeps) {
  const {
    markApprovalStep,
    syncLiveMessages,
    setStatusLabel,
    setLiveSteps,
    setLiveTools,
    setLiveCharts,
    setLiveNextQuestion,
    setStreamingText,
    setError,
    setPendingApproval,
    pendingApprovalRef,
    assistantIdRef,
    chartsRef,
    nextQuestionRef,
    toolArgsRef,
    liveMessagesRef,
    resultRef,
    runErrorRef,
  } = deps

  return {
    onRunStartedEvent: () => {
      setStatusLabel("Agents connected…")
    },
    onStepStartedEvent: ({ event }: { event: { stepName: string } }) => {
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
                  status: "running" as const,
                  detail: stepAction(name),
                }
              : s.status === "running"
                ? { ...s, status: "completed" as const }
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
    onStepFinishedEvent: ({
      event,
    }: {
      event: {
        stepName: string
        metadata?: { detail?: string; status?: string }
      }
    }) => {
      const name = event.stepName
      const meta = event.metadata
      const detail = meta?.detail || stepAction(name)
      const failed = meta?.status === "failed"
      const awaiting = meta?.status === "pending"
      setLiveSteps((prev) => {
        const status = failed
          ? ("failed" as const)
          : awaiting
            ? ("awaiting_approval" as const)
            : ("completed" as const)
        const exists = prev.some((s) => s.name === name)
        if (!exists) {
          return [...prev, { name, status, detail }]
        }
        return prev.map((s) =>
          s.name === name ? { ...s, status, detail } : s
        )
      })
      if (awaiting) {
        setStatusLabel("Waiting for your approval…")
      }
    },
    onToolCallStartEvent: ({
      event,
    }: {
      event: { toolCallId: string; toolCallName: string }
    }) => {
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
    onToolCallArgsEvent: ({
      event,
    }: {
      event: { toolCallId: string; delta: string }
    }) => {
      const next = `${toolArgsRef.current[event.toolCallId] || ""}${event.delta}`
      toolArgsRef.current[event.toolCallId] = next
      setLiveTools((prev) =>
        prev.map((t) =>
          t.id === event.toolCallId ? { ...t, args: next } : t
        )
      )
    },
    onToolCallEndEvent: ({ event }: { event: { toolCallId: string } }) => {
      setLiveTools((prev) =>
        prev.map((t) =>
          t.id === event.toolCallId ? { ...t, status: "completed" } : t
        )
      )
    },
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
              {
                name: step,
                status: "running" as const,
                detail,
              },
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
