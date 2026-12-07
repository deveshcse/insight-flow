import type { HttpAgent } from "@ag-ui/client"
import type { QueryClient } from "@tanstack/react-query"

import { analysisKeys } from "@/features/analysis/api/query-keys"
import { parseCharts } from "@/features/analysis/lib/chart-spec"
import type { HitlApproval } from "@/features/analysis/types"

import {
  seedConversationCache,
  upsertConversationListEntry,
} from "./seed-conversation-cache"
import type { RunResult, SubscriberDeps } from "./types"

type SettleDeps = Pick<
  SubscriberDeps,
  | "pendingApprovalRef"
  | "resultRef"
  | "runErrorRef"
  | "chartsRef"
  | "nextQuestionRef"
  | "liveMessagesRef"
> & {
  queryClient: QueryClient
  setIsRunning: (value: boolean) => void
  shareTokenRef?: { current: string | null }
}

export function settleAskResult(
  deps: SettleDeps,
  agent: HttpAgent,
  runResult: { result?: unknown },
  ids: string[],
  question: string
): RunResult {
  const nested = (runResult.result || {}) as {
    conversation_id?: string
    created?: boolean
    charts?: unknown
    interrupted?: boolean
  }
  const hitl = deps.pendingApprovalRef.current as HitlApproval | null
  const interrupted =
    Boolean(hitl) ||
    Boolean(nested.interrupted) ||
    Boolean(agent.pendingInterrupts?.length)

  if (interrupted) {
    return settleInterrupt(deps, nested, hitl, ids, question)
  }

  if (nested.conversation_id || nested.charts) {
    const charts = parseCharts(nested.charts)
    deps.resultRef.current = {
      conversationId:
        nested.conversation_id || deps.resultRef.current?.conversationId || "",
      created:
        typeof nested.created === "boolean"
          ? nested.created
          : Boolean(deps.resultRef.current?.created),
      charts: charts.length ? charts : deps.chartsRef.current,
    }
  }

  if (deps.runErrorRef.current) {
    throw new Error(deps.runErrorRef.current)
  }

  const final = deps.resultRef.current
  if (!final?.conversationId) {
    throw new Error(
      deps.runErrorRef.current ||
        "Analysis ended without a conversation id. Retry the question."
    )
  }

  const shareToken = deps.shareTokenRef?.current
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
  return final
}

function settleInterrupt(
  deps: SettleDeps,
  nested: { conversation_id?: string; created?: boolean },
  hitl: HitlApproval | null,
  ids: string[],
  question: string
): RunResult {
  const prior = deps.resultRef.current as RunResult | null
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
    deps.resultRef.current = {
      conversationId: conversationFromRun,
      created,
      charts: [],
      documentIds: ids,
    }
    if (!deps.shareTokenRef?.current) {
      const now = new Date().toISOString()
      const title =
        question.length > 80 ? `${question.slice(0, 77)}...` : question
      upsertConversationListEntry(deps.queryClient, {
        id: conversationFromRun,
        document_id: ids[0] || "",
        title,
        thread_id: conversationFromRun,
        created_at: now,
        updated_at: now,
      })
    }
  }
  deps.setIsRunning(false)
  return {
    conversationId: conversationFromRun,
    created: Boolean(deps.resultRef.current?.created),
    charts: [],
    documentIds: ids,
    interrupted: true,
  }
}
