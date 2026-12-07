import type { HttpAgent } from "@ag-ui/client"
import type { QueryClient } from "@tanstack/react-query"
import { v4 as uuidv4 } from "uuid"

import { readLlmPreference } from "@/features/analysis/lib/llm-preference"
import { ensureAccessToken } from "@/features/auth/lib/refresh-access-token"
import type { ChatMessage } from "@/features/analysis/types"

import { buildAguiSubscriber } from "./build-agui-subscriber"
import {
  createAguiHttpAgent,
  createSharedAguiHttpAgent,
} from "./create-http-agent"
import { formatAguiError } from "./helpers"
import { settleAskResult } from "./settle-ask-result"
import type { RunArgs, RunResult, SubscriberDeps } from "./types"

export type RunAskDeps = SubscriberDeps & {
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

export async function runAguiAsk(
  deps: RunAskDeps,
  args: RunArgs
): Promise<RunResult> {
  const shareToken = (args.shareToken || "").trim() || null
  deps.shareTokenRef.current = shareToken
  let accessToken: string | null = null
  if (!shareToken) {
    accessToken = await ensureAccessToken()
    if (!accessToken) throw new Error("Not authenticated")
  }

  const ids = [
    ...args.documentIds,
    ...(args.documentId && !args.documentIds.includes(args.documentId)
      ? [args.documentId]
      : []),
  ]
  if (!ids.length) throw new Error("Select at least one CSV document")

  const preferred = readLlmPreference()
  const provider =
    (args.llmProvider || preferred?.provider || "").trim() || null
  const model = (args.llmModel || preferred?.model || "").trim() || null

  prepareAskState(deps, {
    question: args.question,
    ids,
    provider,
    model,
    conversationId: args.conversationId,
  })

  const userMessage: ChatMessage = {
    id: uuidv4(),
    role: "user",
    content: args.question,
  }
  deps.syncLiveMessages([userMessage])

  const threadId = args.conversationId || uuidv4()
  const agent = shareToken
    ? createSharedAguiHttpAgent(shareToken, threadId)
    : createAguiHttpAgent(accessToken!, threadId)
  agent.setMessages([
    { id: userMessage.id, role: "user", content: args.question },
  ])
  deps.agentRef.current = agent

  try {
    const runResult = await agent.runAgent(
      {
        runId: uuidv4(),
        forwardedProps: {
          document_id: ids[0],
          document_ids: ids,
          conversation_id: args.conversationId || null,
          llm_provider: provider,
          llm_model: model,
        },
      },
      buildAguiSubscriber(deps)
    )
    return settleAskResult(deps, agent, runResult, ids, args.question)
  } catch (err) {
    throw failAsk(deps, err)
  } finally {
    deps.setIsRunning(false)
    if (!deps.pendingApprovalRef.current) deps.setStatusLabel(null)
    deps.agentRef.current = null
  }
}

function prepareAskState(
  deps: RunAskDeps,
  ctx: {
    question: string
    ids: string[]
    provider: string | null
    model: string | null
    conversationId?: string | null
  }
) {
  deps.setIsRunning(true)
  deps.setError(null)
  deps.runErrorRef.current = null
  deps.setPendingApproval(null)
  deps.pendingApprovalRef.current = null
  deps.setIsResuming(false)
  deps.setLiveTools([])
  deps.setLiveCharts([])
  deps.setLiveNextQuestion(null)
  deps.setStreamingText("")
  deps.setStatusLabel("Connecting to agents…")
  deps.setLiveSteps([])
  deps.assistantIdRef.current = null
  deps.chartsRef.current = []
  deps.nextQuestionRef.current = null
  deps.toolArgsRef.current = {}
  deps.questionRef.current = ctx.question
  deps.documentIdsRef.current = ctx.ids
  deps.llmProviderRef.current = ctx.provider
  deps.llmModelRef.current = ctx.model
  deps.resultRef.current = {
    conversationId: ctx.conversationId || "",
    created: !ctx.conversationId,
    charts: [],
    documentIds: ctx.ids,
  }
}

function failAsk(deps: RunAskDeps, err: unknown): never {
  const message = deps.runErrorRef.current || formatAguiError(err)
  deps.setError(message)
  deps.setStatusLabel(null)
  deps.setLiveSteps((prev) =>
    prev.map((step) =>
      step.status === "running" || step.status === "awaiting_approval"
        ? { ...step, status: "failed", detail: message }
        : step
    )
  )
  throw new Error(message)
}
