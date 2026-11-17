"use client"

import { useCallback, useEffect, useMemo, useState } from "react"
import { useRouter } from "next/navigation"
import { toast } from "sonner"

import { PromptComposer } from "@/components/prompt-composer"
import { Separator } from "@/components/ui/separator"
import { SidebarTrigger } from "@/components/ui/sidebar"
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
import { useAguiRun } from "@/features/analysis/hooks/use-agui-run"
import { useConversation } from "@/features/analysis/hooks/use-conversations"
import { useDocumentSuggestions } from "@/features/analysis/hooks/use-suggestions"
import {
  chartsFromMeta,
  nextQuestionFromMeta,
} from "@/features/analysis/lib/chart-spec"
import type {
  ChatMessage,
  SuggestedQuestion,
} from "@/features/analysis/types"
import { useDocument } from "@/features/documents/hooks/use-documents"
import type { Document } from "@/features/documents/types"

type ChatShellProps = {
  conversationId?: string | null
  title?: string
}

export function ChatShell({
  conversationId = null,
  title = "New chat",
}: ChatShellProps) {
  const router = useRouter()
  const [selectedDocument, setSelectedDocument] = useState<Document | null>(
    null
  )
  const { data: conversation, isLoading } = useConversation(conversationId)
  const lockedDocumentId = conversation?.document_id || null
  const { data: lockedDocument } = useDocument(lockedDocumentId)
  const {
    run,
    isRunning,
    liveMessages,
    liveSteps,
    liveTools,
    liveCharts,
    liveNextQuestion,
    streamingText,
    statusLabel,
    error,
    resetLive,
  } = useAguiRun()

  const activeDocument = selectedDocument || lockedDocument || null
  const activeDocumentId = activeDocument?.id || lockedDocumentId
  const columnsReady = Boolean(activeDocument?.columns_configured_at)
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

  useEffect(() => {
    resetLive()
  }, [conversationId, resetLive])

  const handleDocumentChange = useCallback((document: Document | null) => {
    setSelectedDocument(document)
  }, [])

  const conversationMessages = conversation?.messages

  const messages = useMemo(() => {
    const historyMessages: ChatMessage[] = !conversationMessages
      ? []
      : conversationMessages
          .filter((m) => m.role === "user" || m.role === "assistant")
          .map((m) => ({
            id: m.id,
            role: m.role as "user" | "assistant",
            content: m.content,
            charts:
              m.role === "assistant" ? chartsFromMeta(m.meta) : undefined,
            nextQuestion:
              m.role === "assistant" ? nextQuestionFromMeta(m.meta) : null,
          }))

    if (!conversationId) return liveMessages
    if (liveMessages.length === 0) return historyMessages

    const liveIds = new Set(liveMessages.map((m) => m.id))
    return [
      ...historyMessages.filter((m) => !liveIds.has(m.id)),
      ...liveMessages,
    ]
  }, [conversationId, conversationMessages, liveMessages])

  useEffect(() => {
    if (error) toast.error(error)
  }, [error])

  async function handleAsk(payload: {
    question: string
    document: Document
  }) {
    try {
      const result = await run({
        question: payload.question,
        documentId: payload.document.id,
        conversationId,
      })
      if (!conversationId || result.created) {
        router.push(`/app/c/${result.conversationId}`)
      } else {
        resetLive()
      }
    } catch (err) {
      const detail =
        err instanceof Error ? err.message : "Could not run analysis."
      toast.error(detail)
    }
  }

  async function handleSuggestion(suggestion: SuggestedQuestion) {
    const document = activeDocument
    if (!document) {
      toast.error("Select a CSV document first.")
      return
    }
    await handleAsk({ question: suggestion.question, document })
  }

  const headerTitle = conversation?.title || title
  const hasAssistantReply = liveMessages.some((m) => m.role === "assistant")
  const showLiveTrace =
    isRunning ||
    (!hasAssistantReply &&
      (liveSteps.length > 0 || liveTools.length > 0 || Boolean(statusLabel)))
  const showStreaming = Boolean(streamingText) && !hasAssistantReply
  const isEmpty =
    messages.length === 0 && !showStreaming && !showLiveTrace && !isLoading

  const followUp =
    liveNextQuestion ||
    [...messages]
      .reverse()
      .find((m) => m.role === "assistant" && m.nextQuestion)?.nextQuestion ||
    null

  const starters = starterData?.suggestions || []

  return (
    <div className="absolute inset-0">
      <header className="absolute inset-x-0 top-0 z-20 flex h-14 items-center gap-2 border-b bg-background/95 px-4 backdrop-blur">
        <SidebarTrigger className="-ml-1" />
        <Separator
          orientation="vertical"
          className="mr-1 data-vertical:h-4 data-vertical:self-auto"
        />
        <div className="min-w-0 flex-1">
          <h1 className="truncate text-sm font-medium">{headerTitle}</h1>
          {isRunning && statusLabel ? (
            <p className="truncate text-xs text-muted-foreground">
              <span className="shimmer">{statusLabel}</span>
            </p>
          ) : null}
        </div>
      </header>

      <div className="absolute inset-0 pt-14 pb-30">
        {conversationId && isLoading ? (
          <p className="px-5 py-4 text-sm text-muted-foreground">
            Loading conversation…
          </p>
        ) : isEmpty ? (
          <div className="flex h-full flex-col items-center justify-center gap-6 px-4">
            <div className="max-w-md space-y-2 text-center">
              <p className="text-base font-medium text-foreground">
                {activeDocument
                  ? "Pick a question to get started"
                  : "Ask anything about your CSV"}
              </p>
              <p className="text-sm text-muted-foreground">
                {activeDocument
                  ? "These are the most useful questions for this file. Click one to run it."
                  : "Attach a CSV and we’ll suggest the top questions you can ask."}
              </p>
            </div>
            {activeDocument ? (
              <div className="w-full max-w-2xl">
                <SuggestedQuestions
                  title="Top questions for this file"
                  suggestions={starters}
                  isLoading={startersLoading || startersFetching}
                  disabled={isRunning}
                  onSelect={handleSuggestion}
                />
              </div>
            ) : null}
          </div>
        ) : (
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
                          onSelect={handleSuggestion}
                        />
                      </div>
                    </MessageScrollerItem>
                  ) : null}
                </MessageScrollerContent>
              </MessageScrollerViewport>
              <MessageScrollerButton />
            </MessageScroller>
          </MessageScrollerProvider>
        )}
      </div>

      <div className="absolute inset-x-0 bottom-0 z-20 border-t bg-background/95 p-3 backdrop-blur">
        <div className="mx-auto flex w-full max-w-3xl flex-col gap-3">
          {!isEmpty && !isRunning && showStarters && starters.length > 0 ? (
            <SuggestedQuestions
              title="Or try one of these"
              suggestions={starters.slice(0, 3)}
              disabled={isRunning}
              onSelect={handleSuggestion}
            />
          ) : null}
          <PromptComposer
            conversationId={conversationId}
            lockedDocumentId={lockedDocumentId}
            isRunning={isRunning}
            statusLabel={statusLabel}
            onDocumentChange={handleDocumentChange}
            onAsk={handleAsk}
          />
        </div>
      </div>
    </div>
  )
}
