"use client"

import { PromptComposer } from "@/components/prompt-composer"
import { Separator } from "@/components/ui/separator"
import { SidebarTrigger } from "@/components/ui/sidebar"
import { AskRetryBanner } from "@/features/analysis/components/ask-retry-banner"
import {
  ChatEmptyState,
  ChatThread,
} from "@/features/analysis/components/chat-thread"
import { LlmModelSelect } from "@/features/analysis/components/llm-model-select"
import { SuggestedQuestions } from "@/features/analysis/components/suggested-questions"
import { useChatAsk } from "@/features/analysis/hooks/use-chat-ask"
import { useChatAttachments } from "@/features/analysis/hooks/use-chat-attachments"
import { useLlmOptions } from "@/features/analysis/hooks/use-llm-options"
import { useMergeChatMessages } from "@/features/analysis/hooks/use-merge-chat-messages"
import { useDocumentSuggestions } from "@/features/analysis/hooks/use-suggestions"

type ChatShellProps = {
  conversationId?: string | null
  title?: string
}

export function ChatShell({
  conversationId = null,
  title = "New chat",
}: ChatShellProps) {
  const { conversation, isLoading, attachedDocuments, setAttachedDocuments } =
    useChatAttachments(conversationId)
  const {
    options: llmOptions,
    choice: llmChoice,
    setChoice: setLlmChoice,
  } = useLlmOptions()
  const {
    ask,
    approve,
    askSuggestion,
    abort,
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
    canRetry,
    retryQuestion,
    retryAsk,
    dismissRetry,
  } = useChatAsk(conversationId)

  const messages = useMergeChatMessages(
    conversationId,
    conversation?.messages,
    liveMessages
  )

  const activeDocumentId =
    attachedDocuments[0]?.id || conversation?.document_id || null
  const columnsReady = attachedDocuments.some((d) =>
    Boolean(d.columns_configured_at)
  )
  const showStarters =
    !conversationId &&
    Boolean(activeDocumentId) &&
    columnsReady &&
    !isRunning
  const {
    data: starterData,
    isLoading: startersLoading,
    isFetching: startersFetching,
  } = useDocumentSuggestions(showStarters ? activeDocumentId : null)

  const hasAssistantReply = liveMessages.some((m) => m.role === "assistant")
  const showLiveTrace =
    isRunning ||
    Boolean(pendingApproval) ||
    (!hasAssistantReply &&
      (liveSteps.length > 0 || liveTools.length > 0 || Boolean(statusLabel)))
  const showStreaming = Boolean(streamingText) && !hasAssistantReply
  const isEmpty =
    messages.length === 0 &&
    !showStreaming &&
    !showLiveTrace &&
    !isLoading &&
    !pendingApproval
  const followUp =
    (!isRunning && liveNextQuestion) ||
    (!isRunning &&
      [...messages].reverse().find((m) => m.role === "assistant")
        ?.nextQuestion) ||
    null
  const starters = starterData?.suggestions || []
  const onSuggestion = (s: (typeof starters)[number]) => {
    void askSuggestion(s, attachedDocuments)
  }

  return (
    <div className="relative flex h-full min-h-0 flex-1 flex-col">
      <header className="flex h-14 shrink-0 items-center gap-2 border-b px-4">
        <SidebarTrigger className="-ms-1" />
        <Separator orientation="vertical" className="me-2 h-4" />
        <h1 className="truncate text-sm font-medium">
          {conversation?.title || title}
        </h1>
      </header>

      <div className="relative min-h-0 flex-1 overflow-hidden pb-30">
        {isEmpty ? (
          <ChatEmptyState
            hasAttachments={attachedDocuments.length > 0}
            starters={starters}
            startersLoading={startersLoading || startersFetching}
            disabled={isRunning}
            onSuggestion={onSuggestion}
          />
        ) : (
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
            approvalBusy={isResuming}
            followUp={followUp}
            onApprove={() => void approve(true)}
            onCancelApproval={() => void approve(false)}
            onSuggestion={onSuggestion}
          />
        )}
      </div>

      <div className="absolute inset-x-0 bottom-0 z-20 border-t bg-background/95 p-3 backdrop-blur">
        <div className="mx-auto flex w-full max-w-3xl flex-col gap-3">
          {canRetry && retryQuestion ? (
            <AskRetryBanner
              question={retryQuestion}
              error={error}
              busy={isRunning}
              onRetry={() => void retryAsk()}
              onDismiss={dismissRetry}
            />
          ) : null}
          {!isEmpty && !isRunning && showStarters && starters.length > 0 ? (
            <SuggestedQuestions
              title="Or try one of these"
              suggestions={starters.slice(0, 3)}
              disabled={isRunning}
              onSelect={onSuggestion}
            />
          ) : null}
          <div className="flex flex-wrap items-center justify-between gap-2 px-1">
            <LlmModelSelect
              options={llmOptions}
              value={llmChoice}
              disabled={isRunning || Boolean(pendingApproval)}
              onChange={setLlmChoice}
            />
          </div>
          <PromptComposer
            conversationId={conversationId}
            attachedDocuments={attachedDocuments}
            isRunning={isRunning || Boolean(pendingApproval)}
            statusLabel={statusLabel}
            onDocumentsChange={setAttachedDocuments}
            onAsk={(payload) =>
              ask({
                ...payload,
                ...(llmChoice
                  ? {
                      provider: llmChoice.provider,
                      model: llmChoice.model,
                    }
                  : {}),
              })
            }
            onStop={() => {
              if (pendingApproval) void approve(false)
              else abort()
            }}
          />
        </div>
      </div>
    </div>
  )
}
