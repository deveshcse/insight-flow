import type { HttpAgent } from "@ag-ui/client"
import { buildResumeArray } from "@ag-ui/client"
import type { QueryClient } from "@tanstack/react-query"
import { v4 as uuidv4 } from "uuid"

import { analysisKeys } from "@/features/analysis/api/query-keys"
import { parseCharts } from "@/features/analysis/lib/chart-spec"
import { ensureAccessToken } from "@/features/auth/lib/refresh-access-token"
import { buildAguiSubscriber } from "./build-agui-subscriber"
import {
  createAguiHttpAgent,
  createSharedAguiHttpAgent,
} from "./create-http-agent"
import { formatAguiError } from "./helpers"
import { seedConversationCache } from "./seed-conversation-cache"
import type { RunResult, SubscriberDeps } from "./types"

export type RunResumeDeps = SubscriberDeps & {
  queryClient: QueryClient
  agentRef: { current: HttpAgent | null }
  questionRef: { current: string }
  documentIdsRef: { current: string[] }
  llmProviderRef: { current: string | null }
  llmModelRef: { current: string | null }
  shareTokenRef: { current: string | null }
  setIsRunning: (value: boolean) => void
  setIsResuming: (value: boolean) => void
}

export async function resumeAguiAsk(
  deps: RunResumeDeps,
  approved: boolean
): Promise<RunResult | null> {
  const pending = deps.pendingApprovalRef.current
  if (!pending) return null

  const shareToken = deps.shareTokenRef.current
  let accessToken: string | null = null
  if (!shareToken) {
    accessToken = await ensureAccessToken()
    if (!accessToken) throw new Error("Not authenticated")
  }

  prepareResumeState(deps, approved)

  const ids = pending.documentIds.length
    ? pending.documentIds
    : deps.documentIdsRef.current
  const conversationId = pending.conversationId
  const question = deps.questionRef.current || " "
  const agent = shareToken
    ? createSharedAguiHttpAgent(shareToken, conversationId)
    : createAguiHttpAgent(accessToken!, conversationId)
  agent.setMessages([{ id: uuidv4(), role: "user", content: question }])
  deps.agentRef.current = agent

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
        runId: uuidv4(),
        resume,
        forwardedProps: {
          document_id: ids[0],
          document_ids: ids,
          conversation_id: conversationId,
          llm_provider: deps.llmProviderRef.current,
          llm_model: deps.llmModelRef.current,
        },
      },
      buildAguiSubscriber(deps)
    )
    return settleResumeResult(deps, runResult, ids, conversationId)
  } catch (err) {
    const message = deps.runErrorRef.current || formatAguiError(err)
    deps.setError(message)
    deps.setStatusLabel(null)
    throw new Error(message)
  } finally {
    deps.setIsResuming(false)
    deps.setIsRunning(false)
    deps.setStatusLabel(null)
    deps.agentRef.current = null
  }
}

function prepareResumeState(deps: RunResumeDeps, approved: boolean) {
  deps.setIsResuming(true)
  deps.setIsRunning(true)
  deps.setError(null)
  deps.runErrorRef.current = null
  deps.setPendingApproval(null)
  deps.pendingApprovalRef.current = null
  deps.setStatusLabel(
    approved ? "Resuming analysis…" : "Cancelling analysis…"
  )
  deps.setLiveSteps((prev) =>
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
}

function settleResumeResult(
  deps: RunResumeDeps,
  runResult: { result?: unknown },
  ids: string[],
  conversationId: string
): RunResult | null {
  if (deps.runErrorRef.current) {
    throw new Error(deps.runErrorRef.current)
  }

  const nested = (runResult.result || {}) as {
    conversation_id?: string
    created?: boolean
    charts?: unknown
  }
  if (nested.conversation_id || nested.charts) {
    const charts = parseCharts(nested.charts)
    deps.resultRef.current = {
      conversationId: nested.conversation_id || conversationId || "",
      created:
        typeof nested.created === "boolean"
          ? nested.created
          : Boolean(deps.resultRef.current?.created),
      charts: charts.length ? charts : deps.chartsRef.current,
    }
  }

  const final = deps.resultRef.current
  const shareToken = deps.shareTokenRef.current
  if (
    final?.conversationId &&
    deps.liveMessagesRef.current.some((m) => m.role === "assistant")
  ) {
    seedConversationCache({
      queryClient: deps.queryClient,
      final,
      documentIds: ids,
      liveMessages: deps.liveMessagesRef.current,
      chartsFallback: deps.chartsRef.current,
      nextQuestionFallback: deps.nextQuestionRef.current,
      detailQueryKey: shareToken
        ? analysisKeys.sharedConversation(shareToken)
        : undefined,
      skipListUpsert: Boolean(shareToken),
    })
  }
  if (shareToken) {
    void deps.queryClient.invalidateQueries({
      queryKey: analysisKeys.sharedConversation(shareToken),
      refetchType: "active",
    })
    return final
  }
  void deps.queryClient.invalidateQueries({
    queryKey: analysisKeys.conversations(),
    refetchType: "active",
  })
  if (conversationId) {
    void deps.queryClient.invalidateQueries({
      queryKey: analysisKeys.conversation(conversationId),
      refetchType: "active",
    })
  }
  return final
}
