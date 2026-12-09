"use client"

import { useCallback } from "react"

import { DashboardHeaderActions } from "@/components/dashboard-header-actions"
import { ChatComposerDock } from "@/features/analysis/components/chat-composer-dock"
import { ChatLivePane } from "@/features/analysis/components/chat-live-pane"
import { ConversationShareMenu } from "@/features/analysis/components/conversation-share-menu"
import { useChatAsk } from "@/features/analysis/hooks/use-chat-ask"
import { useChatAttachments } from "@/features/analysis/hooks/use-chat-attachments"
import { useLlmOptions } from "@/features/analysis/hooks/use-llm-options"
import { useMergeChatMessages } from "@/features/analysis/hooks/use-merge-chat-messages"
import { useDocumentSuggestions } from "@/features/analysis/hooks/use-suggestions"
import { useDashboardHeader } from "@/features/dashboard/hooks/use-dashboard-header"
import type { SuggestedQuestion } from "@/features/analysis/types"
import type { Document } from "@/features/documents/types"

const EMPTY_STARTERS: SuggestedQuestion[] = []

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
  const isLoadingConversation =
    Boolean(conversationId) &&
    isLoading &&
    messages.length === 0 &&
    !showStreaming &&
    !showLiveTrace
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
  const starters = starterData?.suggestions ?? EMPTY_STARTERS
  const isBusy = isRunning || Boolean(pendingApproval)

  useDashboardHeader({
    title: conversation?.title || title,
    busy: isLoading && !conversation,
  })

  const onSuggestion = useCallback(
    (suggestion: SuggestedQuestion) => {
      void askSuggestion(suggestion, attachedDocuments)
    },
    [askSuggestion, attachedDocuments]
  )

  const onApprove = useCallback(() => {
    void approve(true)
  }, [approve])

  const onCancelApproval = useCallback(() => {
    void approve(false)
  }, [approve])

  const onAsk = useCallback(
    (payload: { question: string; documents: Document[] }) => ask(payload),
    [ask]
  )

  const onStop = useCallback(() => {
    if (pendingApproval) void approve(false)
    else abort()
  }, [abort, approve, pendingApproval])

  const onRetry = useCallback(() => {
    void retryAsk()
  }, [retryAsk])

  return (
    <div className="relative flex h-full min-h-0 flex-1 flex-col">
      {conversationId ? (
        <DashboardHeaderActions>
          <ConversationShareMenu conversationId={conversationId} />
        </DashboardHeaderActions>
      ) : null}
      <div className="relative min-h-0 flex-1 overflow-hidden pb-24">
        <ChatLivePane
          isEmpty={isEmpty}
          isLoadingConversation={isLoadingConversation}
          hasAttachments={attachedDocuments.length > 0}
          starters={starters}
          startersLoading={startersLoading || startersFetching}
          isRunning={isRunning}
          messages={messages}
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
          conversationId={conversationId}
          enableFeedback
          onApprove={onApprove}
          onCancelApproval={onCancelApproval}
          onSuggestion={onSuggestion}
        />
      </div>

      <ChatComposerDock
        conversationId={conversationId}
        attachedDocuments={attachedDocuments}
        isBusy={isBusy}
        statusLabel={statusLabel}
        llmOptions={llmOptions}
        llmChoice={llmChoice}
        canRetry={canRetry}
        retryQuestion={retryQuestion}
        error={error}
        showStarterChips={!isEmpty && !isRunning && showStarters}
        starters={starters}
        onLlmChange={setLlmChoice}
        onDocumentsChange={setAttachedDocuments}
        onAsk={onAsk}
        onStop={onStop}
        onRetry={onRetry}
        onDismissRetry={dismissRetry}
        onSuggestion={onSuggestion}
      />
    </div>
  )
}
