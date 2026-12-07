"use client"

import { useCallback } from "react"
import { DashboardHeaderActions } from "@/components/dashboard-header-actions"
import { Badge } from "@/components/ui/badge"
import { ChatComposerDock } from "@/features/analysis/components/chat-composer-dock"
import { ChatLivePane } from "@/features/analysis/components/chat-live-pane"
import { SharedChatLinkExpired } from "@/features/analysis/components/shared-chat-link-expired"
import { useChatAsk } from "@/features/analysis/hooks/use-chat-ask"
import { useMergeChatMessages } from "@/features/analysis/hooks/use-merge-chat-messages"
import { useSharedChatAttachments } from "@/features/analysis/hooks/use-shared-chat-attachments"
import { useSharedConversation } from "@/features/analysis/hooks/use-shared-conversation"
import { sharedAccessBadgeLabel } from "@/features/analysis/lib/shared-access-badge-label"
import { ShareSessionProvider } from "@/features/analysis/share-session"
import type { SuggestedQuestion } from "@/features/analysis/types"
import { useDashboardHeader } from "@/features/dashboard/hooks/use-dashboard-header"
import type { Document } from "@/features/documents/types"

const ALLOW_ADD_TO_REPORT = true

type SharedChatShellProps = {
  shareToken: string
}

export function SharedChatShell({ shareToken }: SharedChatShellProps) {
  const {
    data,
    isLoading,
    isError,
    error: shareLoadError,
  } = useSharedConversation(shareToken)
  const conversationId = data?.id ?? null
  const allowAsk = data?.allow_ask !== false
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
  } = useChatAsk(conversationId, { shareToken })

  const messages = useMergeChatMessages(
    conversationId,
    data?.messages,
    liveMessages
  )
  const { attachedDocuments, setAttachedDocuments } = useSharedChatAttachments(
    shareToken,
    data,
    allowAsk && !isError
  )

  const hasAssistantReply = liveMessages.some((m) => m.role === "assistant")
  const showLiveTrace =
    isRunning ||
    Boolean(pendingApproval) ||
    (!hasAssistantReply &&
      (liveSteps.length > 0 || liveTools.length > 0 || Boolean(statusLabel)))
  const showStreaming = Boolean(streamingText) && !hasAssistantReply
  const isLoadingConversation =
    isLoading && messages.length === 0 && !showStreaming && !showLiveTrace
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
  const isBusy = isRunning || Boolean(pendingApproval)

  useDashboardHeader({
    title: data?.title || "Shared conversation",
    busy: isLoading && !data,
  })

  const onSuggestion = useCallback(
    (suggestion: SuggestedQuestion) => {
      void askSuggestion(suggestion, attachedDocuments)
    },
    [askSuggestion, attachedDocuments]
  )
  const onAsk = useCallback(
    (payload: { question: string; documents: Document[] }) => ask(payload),
    [ask]
  )
  const onStop = useCallback(() => {
    if (pendingApproval) void approve(false)
    else abort()
  }, [abort, approve, pendingApproval])

  if (isError) {
    return <SharedChatLinkExpired error={shareLoadError} />
  }

  return (
    <ShareSessionProvider shareToken={shareToken}>
      <div className="relative flex h-full min-h-0 flex-1 flex-col">
        <DashboardHeaderActions>
          <Badge variant="secondary" className="font-normal">
            {sharedAccessBadgeLabel(allowAsk, ALLOW_ADD_TO_REPORT)}
          </Badge>
        </DashboardHeaderActions>

        <div
          className={
            allowAsk
              ? "relative min-h-0 flex-1 overflow-hidden pb-24"
              : "relative min-h-0 flex-1 overflow-hidden"
          }
        >
          <ChatLivePane
            isEmpty={isEmpty}
            isLoadingConversation={isLoadingConversation}
            hasAttachments={attachedDocuments.length > 0}
            starters={[]}
            startersLoading={false}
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
            enableAddToReport={ALLOW_ADD_TO_REPORT}
            onApprove={() => void approve(true)}
            onCancelApproval={() => void approve(false)}
            onSuggestion={onSuggestion}
          />
        </div>

        {allowAsk ? (
          <ChatComposerDock
            conversationId={conversationId}
            attachedDocuments={attachedDocuments}
            isBusy={isBusy}
            statusLabel={statusLabel}
            llmOptions={[]}
            llmChoice={null}
            canRetry={canRetry}
            retryQuestion={retryQuestion}
            error={error}
            showStarterChips={false}
            starters={[]}
            onLlmChange={() => undefined}
            onDocumentsChange={setAttachedDocuments}
            onAsk={onAsk}
            onStop={onStop}
            onRetry={() => void retryAsk()}
            onDismissRetry={dismissRetry}
            onSuggestion={onSuggestion}
          />
        ) : null}
      </div>
    </ShareSessionProvider>
  )
}
