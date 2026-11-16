"use client"

import { useEffect, useMemo } from "react"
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
import { useAguiRun } from "@/features/analysis/hooks/use-agui-run"
import { useConversation } from "@/features/analysis/hooks/use-conversations"
import { chartsFromMeta } from "@/features/analysis/lib/chart-spec"
import type { ChatMessage } from "@/features/analysis/types"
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
  const { data: conversation, isLoading } = useConversation(conversationId)
  const {
    run,
    isRunning,
    liveMessages,
    liveSteps,
    liveTools,
    liveCharts,
    streamingText,
    statusLabel,
    error,
    resetLive,
  } = useAguiRun()

  useEffect(() => {
    resetLive()
  }, [conversationId, resetLive])

  const conversationMessages = conversation?.messages

  const messages = useMemo(() => {
    const roleRank = { user: 0, assistant: 1, system: 2 } as const
    const historyMessages: ChatMessage[] = !conversationMessages
      ? []
      : [...conversationMessages]
          .filter((m) => m.role === "user" || m.role === "assistant")
          .sort((a, b) => {
            const time =
              new Date(a.created_at).getTime() - new Date(b.created_at).getTime()
            if (time !== 0) return time
            // Same timestamp (common for saved pairs): question before answer.
            return (
              (roleRank[a.role as keyof typeof roleRank] ?? 9) -
              (roleRank[b.role as keyof typeof roleRank] ?? 9)
            )
          })
          .map((m) => ({
            id: m.id,
            role: m.role as "user" | "assistant",
            content: m.content,
            charts: m.role === "assistant" ? chartsFromMeta(m.meta) : undefined,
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

  const headerTitle = conversation?.title || title
  const lockedDocumentId = conversation?.document_id || null
  const hasAssistantReply = liveMessages.some((m) => m.role === "assistant")
  const showLiveTrace =
    isRunning ||
    (!hasAssistantReply &&
      (liveSteps.length > 0 || liveTools.length > 0 || Boolean(statusLabel)))
  const showStreaming = Boolean(streamingText) && !hasAssistantReply
  const isEmpty =
    messages.length === 0 && !showStreaming && !showLiveTrace && !isLoading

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
          <div className="flex h-full items-center justify-center px-4">
            <div className="max-w-md space-y-2 text-center">
              <p className="text-base font-medium text-foreground">
                Ask anything about your CSV
              </p>
              <p className="text-sm text-muted-foreground">
                Attach a file, then ask. You&apos;ll see discovery, planning, and
                exploration progress as the answer streams in.
              </p>
            </div>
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
                        index === messages.length - 1 && !showStreaming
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
                </MessageScrollerContent>
              </MessageScrollerViewport>
              <MessageScrollerButton />
            </MessageScroller>
          </MessageScrollerProvider>
        )}
      </div>

      <div className="absolute inset-x-0 bottom-0 z-20 border-t bg-background/95 p-3 backdrop-blur">
        <div className="mx-auto w-full max-w-3xl">
          <PromptComposer
            conversationId={conversationId}
            lockedDocumentId={lockedDocumentId}
            isRunning={isRunning}
            statusLabel={statusLabel}
            onAsk={handleAsk}
          />
        </div>
      </div>
    </div>
  )
}
