"use client"

import { useCallback, useMemo } from "react"
import Link from "next/link"

import { SiteLogo } from "@/components/site-logo"
import { DashboardHeaderActions } from "@/components/dashboard-header-actions"
import { Badge } from "@/components/ui/badge"
import { ChatComposerDock } from "@/features/analysis/components/chat-composer-dock"
import { ChatLivePane } from "@/features/analysis/components/chat-live-pane"
import { useChatAsk } from "@/features/analysis/hooks/use-chat-ask"
import { useMergeChatMessages } from "@/features/analysis/hooks/use-merge-chat-messages"
import { useSharedConversation } from "@/features/analysis/hooks/use-shared-conversation"
import { documentsFromConversation } from "@/features/analysis/lib/conversation-documents"
import { ShareSessionProvider } from "@/features/analysis/share-session"
import type { SuggestedQuestion } from "@/features/analysis/types"
import { useDashboardHeader } from "@/features/dashboard/hooks/use-dashboard-header"
import type { Document } from "@/features/documents/types"

type SharedChatShellProps = {
  shareToken: string
}

export function SharedChatShell({ shareToken }: SharedChatShellProps) {
  const { data, isLoading, isError } = useSharedConversation(shareToken)
  const conversationId = data?.id ?? null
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
  const attachedDocuments = useMemo(
    () => (data ? documentsFromConversation(data, undefined) : []),
    [data]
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
  const allowAsk = data?.allow_ask !== false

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
    return (
      <div className="mx-auto flex h-full w-full max-w-lg flex-col justify-center gap-3 px-4">
        <SiteLogo />
        <h1 className="text-lg font-semibold">Shared chat unavailable</h1>
        <p className="text-sm text-muted-foreground">
          This link may be invalid or revoked.
        </p>
        <Link href="/" className="text-sm text-primary underline-offset-4 hover:underline">
          Back to InsightFlow
        </Link>
      </div>
    )
  }

  return (
    <ShareSessionProvider shareToken={shareToken}>
      <div className="relative flex h-full min-h-0 flex-1 flex-col">
        <DashboardHeaderActions>
          <Badge variant="secondary" className="font-normal">
            {allowAsk ? "Shared · ask enabled" : "Shared · view only"}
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
            enableAddToReport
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
            attachmentsLocked
            onLlmChange={() => undefined}
            onDocumentsChange={() => undefined}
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
