"use client"

import {
  ChatEmptyState,
  ChatThread,
} from "@/features/analysis/components/chat-thread"
import { ChatThreadSkeleton } from "@/features/analysis/components/chat-thread-skeleton"
import type {
  ChartSpec,
  ChatMessage,
  HitlApproval,
  LiveStep,
  LiveToolCall,
  SuggestedQuestion,
} from "@/features/analysis/types"

type ChatLivePaneProps = {
  isEmpty: boolean
  isLoadingConversation: boolean
  hasAttachments: boolean
  starters: SuggestedQuestion[]
  startersLoading: boolean
  isRunning: boolean
  messages: ChatMessage[]
  showLiveTrace: boolean
  showStreaming: boolean
  streamingText: string
  liveCharts: ChartSpec[]
  liveSteps: LiveStep[]
  liveTools: LiveToolCall[]
  statusLabel: string | null
  pendingApproval: HitlApproval | null
  approvalBusy: boolean
  followUp: SuggestedQuestion | null
  conversationId: string | null
  enableAddToReport?: boolean
  enableFeedback?: boolean
  onApprove: () => void
  onCancelApproval: () => void
  onSuggestion: (suggestion: SuggestedQuestion) => void
}

export function ChatLivePane({
  isEmpty,
  isLoadingConversation,
  hasAttachments,
  starters,
  startersLoading,
  isRunning,
  messages,
  showLiveTrace,
  showStreaming,
  streamingText,
  liveCharts,
  liveSteps,
  liveTools,
  statusLabel,
  pendingApproval,
  approvalBusy,
  followUp,
  conversationId,
  enableAddToReport = true,
  enableFeedback = false,
  onApprove,
  onCancelApproval,
  onSuggestion,
}: ChatLivePaneProps) {
  if (isLoadingConversation) {
    return <ChatThreadSkeleton />
  }

  if (isEmpty) {
    return (
      <ChatEmptyState
        hasAttachments={hasAttachments}
        starters={starters}
        startersLoading={startersLoading}
        disabled={isRunning}
        onSuggestion={onSuggestion}
      />
    )
  }

  return (
    <ChatThread
      messages={messages}
      isRunning={isRunning}
      showLiveTrace={showLiveTrace}
      showStreaming={showStreaming}
      streamingText={streamingText}
      liveCharts={liveCharts}
      liveSteps={liveSteps}
      liveTools={liveTools}
      statusLabel={statusLabel}
      pendingApproval={pendingApproval}
      approvalBusy={approvalBusy}
      followUp={followUp}
      conversationId={conversationId}
      enableAddToReport={enableAddToReport}
      enableFeedback={enableFeedback}
      onApprove={onApprove}
      onCancelApproval={onCancelApproval}
      onSuggestion={onSuggestion}
    />
  )
}
