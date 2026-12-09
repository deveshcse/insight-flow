"use client"

import {
  MessageScroller,
  MessageScrollerButton,
  MessageScrollerContent,
  MessageScrollerItem,
  MessageScrollerProvider,
  MessageScrollerViewport,
} from "@/components/ui/message-scroller"
import { AgentTrace } from "@/features/analysis/components/agent-trace"
import {
  AssistantMessage,
  UserMessage,
} from "@/features/analysis/components/assistant-message"
import { SuggestedQuestions } from "@/features/analysis/components/suggested-questions"
import type {
  ChartSpec,
  ChatMessage,
  HitlApproval,
  LiveStep,
  LiveToolCall,
  SuggestedQuestion,
} from "@/features/analysis/types"

export { ChatEmptyState } from "@/features/analysis/components/chat-empty-state"

type ChatThreadProps = {
  messages: ChatMessage[]
  isRunning: boolean
  showLiveTrace: boolean
  showStreaming: boolean
  streamingText: string
  liveCharts: ChartSpec[]
  liveSteps: LiveStep[]
  liveTools: LiveToolCall[]
  statusLabel?: string | null
  pendingApproval?: HitlApproval | null
  approvalBusy?: boolean
  followUp: SuggestedQuestion | null
  conversationId?: string | null
  enableAddToReport?: boolean
  enableFeedback?: boolean
  onApprove: () => void
  onCancelApproval: () => void
  onSuggestion: (suggestion: SuggestedQuestion) => void
}

function priorUserQuestion(
  messages: ChatMessage[],
  assistantIndex: number
): string | null {
  for (let i = assistantIndex - 1; i >= 0; i -= 1) {
    if (messages[i]?.role === "user") {
      return messages[i].content || null
    }
  }
  return null
}

export function ChatThread({
  messages,
  isRunning,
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
}: ChatThreadProps) {
  const liveQuestion =
    [...messages].reverse().find((m) => m.role === "user")?.content || null
  const canAddToReport = enableAddToReport && !isRunning
  const canSendFeedback = enableFeedback && !isRunning

  return (
    <MessageScrollerProvider>
      <MessageScroller className="h-full">
        <MessageScrollerViewport>
          <MessageScrollerContent className="mx-auto w-full max-w-3xl gap-6 px-4 py-6">
            {messages.map((message, index) => (
              <MessageScrollerItem
                key={message.id}
                scrollAnchor={
                  index === messages.length - 1 &&
                  !showStreaming &&
                  !followUp
                }
              >
                {message.role === "assistant" ? (
                  <AssistantMessage
                    content={message.content}
                    charts={message.charts}
                    question={priorUserQuestion(messages, index)}
                    conversationId={conversationId}
                    messageId={message.id}
                    explorerCode={message.toolCode}
                    documentId={message.sourceDocumentId}
                    documentName={message.sourceDocumentName}
                    enableAddToReport={canAddToReport}
                    enableFeedback={canSendFeedback}
                  />
                ) : (
                  <UserMessage content={message.content} />
                )}
              </MessageScrollerItem>
            ))}

            {showLiveTrace ? (
              <MessageScrollerItem scrollAnchor={!showStreaming}>
                <div className="pl-10">
                  <AgentTrace
                    steps={liveSteps}
                    tools={liveTools}
                    statusLabel={statusLabel}
                    pendingApproval={pendingApproval}
                    approvalBusy={approvalBusy}
                    onApprove={onApprove}
                    onCancelApproval={onCancelApproval}
                  />
                </div>
              </MessageScrollerItem>
            ) : null}

            {showStreaming ? (
              <MessageScrollerItem scrollAnchor>
                <AssistantMessage
                  content={streamingText}
                  charts={liveCharts}
                  streaming
                  question={liveQuestion}
                  conversationId={conversationId}
                />
              </MessageScrollerItem>
            ) : null}

            {!isRunning && followUp ? (
              <MessageScrollerItem scrollAnchor>
                <div className="pl-10">
                  <SuggestedQuestions
                    title="Ask next"
                    suggestions={[followUp]}
                    disabled={isRunning}
                    onSelect={onSuggestion}
                  />
                </div>
              </MessageScrollerItem>
            ) : null}
          </MessageScrollerContent>
        </MessageScrollerViewport>
        <MessageScrollerButton />
      </MessageScroller>
    </MessageScrollerProvider>
  )
}
