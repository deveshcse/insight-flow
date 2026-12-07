"use client"

import { useCallback, useRef, useState } from "react"
import type { HttpAgent } from "@ag-ui/client"
import { useQueryClient } from "@tanstack/react-query"
import { v4 as uuidv4 } from "uuid"

import type {
  ChartSpec,
  ChatMessage,
  HitlApproval,
  LiveStep,
  LiveToolCall,
  SuggestedQuestion,
} from "@/features/analysis/types"

import { runAguiAsk } from "./agui/run-ask"
import { resumeAguiAsk } from "./agui/run-resume"
import type { RunArgs, RunResult } from "./agui/types"

/** Thin orchestrator: live AG-UI state + run / resume / abort. */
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
  const shareTokenRef = useRef<string | null>(null)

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

  const sessionDeps = {
    queryClient,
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
    agentRef,
    questionRef,
    documentIdsRef,
    llmProviderRef,
    llmModelRef,
    shareTokenRef,
    setIsRunning,
    setIsResuming,
  }

  const run = useCallback(
    (args: RunArgs) => runAguiAsk(sessionDeps, args),
    // sessionDeps fields are stable setters/refs except markApprovalStep/syncLiveMessages
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [markApprovalStep, queryClient, syncLiveMessages]
  )

  const resolveApproval = useCallback(
    (approved: boolean) => resumeAguiAsk(sessionDeps, approved),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [markApprovalStep, queryClient, syncLiveMessages]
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
    syncLiveMessages([
      ...liveMessagesRef.current,
      {
        id: uuidv4(),
        role: "assistant",
        content: "Stopped. You can ask again anytime.",
      },
    ])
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
