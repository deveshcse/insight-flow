import type {
  Dispatch,
  MutableRefObject,
  SetStateAction,
} from "react"

import type {
  ChartSpec,
  ChatMessage,
  HitlApproval,
  LiveStep,
  LiveToolCall,
  SuggestedQuestion,
} from "@/features/analysis/types"

export type RunArgs = {
  question: string
  documentId?: string
  documentIds: string[]
  conversationId?: string | null
  llmProvider?: string | null
  llmModel?: string | null
  /** When set, ask/resume hit the public share AG-UI endpoint (no Bearer). */
  shareToken?: string | null
}

export type RunResult = {
  conversationId: string
  created: boolean
  charts: ChartSpec[]
  documentIds?: string[]
  interrupted?: boolean
}

export type SubscriberDeps = {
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
