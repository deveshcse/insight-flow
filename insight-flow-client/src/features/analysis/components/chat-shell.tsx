"use client"

import { useEffect, useMemo, useRef } from "react"
import { useRouter } from "next/navigation"
import { toast } from "sonner"

import { PromptComposer } from "@/components/prompt-composer"
import { Separator } from "@/components/ui/separator"
import { SidebarTrigger } from "@/components/ui/sidebar"
import { AssistantMessage } from "@/features/analysis/components/assistant-message"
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
  const bottomRef = useRef<HTMLDivElement>(null)
  const { data: conversation, isLoading } = useConversation(conversationId)
  const {
    run,
    isRunning,
    liveMessages,
    liveSteps,
    liveCharts,
    streamingText,
    error,
    resetLive,
  } = useAguiRun()

  useEffect(() => {
    resetLive()
  }, [conversationId, resetLive])

  const historyMessages: ChatMessage[] = useMemo(() => {
    if (!conversation?.messages) return []
    return conversation.messages
      .filter((m) => m.role === "user" || m.role === "assistant")
      .map((m) => ({
        id: m.id,
        role: m.role as "user" | "assistant",
        content: m.content,
        charts:
          m.role === "assistant" ? chartsFromMeta(m.meta) : undefined,
      }))
  }, [conversation?.messages])

  const messages = useMemo(() => {
    if (!conversationId) return liveMessages
    if (liveMessages.length === 0) return historyMessages
    return [...historyMessages, ...liveMessages]
  }, [conversationId, historyMessages, liveMessages])

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" })
  }, [messages, streamingText, liveSteps, liveCharts])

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
  const isEmpty = messages.length === 0 && !streamingText && !isLoading

  return (
    <div className="absolute inset-0">
      <header className="absolute inset-x-0 top-0 z-20 flex h-14 items-center gap-2 border-b bg-background/95 px-4 backdrop-blur">
        <SidebarTrigger className="-ml-1" />
        <Separator
          orientation="vertical"
          className="mr-1 data-vertical:h-4 data-vertical:self-auto"
        />
        <h1 className="truncate text-sm font-medium">{headerTitle}</h1>
      </header>

      <div className="absolute inset-0 overflow-y-auto px-4 pt-14 pb-32">
        {conversationId && isLoading ? (
          <p className="px-1 py-4 text-sm text-muted-foreground">
            Loading conversation…
          </p>
        ) : isEmpty ? (
          <div className="flex h-full items-center justify-center px-4">
            <p className="max-w-md text-center text-sm text-muted-foreground">
              Attach a CSV and ask a question. Discovery, planning, and the CSV
              Explorer prepare data on the backend; charts render here.
            </p>
          </div>
        ) : (
          <div className="mx-auto flex w-full max-w-3xl flex-col gap-4 py-4">
            {messages.map((message) =>
              message.role === "assistant" ? (
                <AssistantMessage
                  key={message.id}
                  content={message.content}
                  charts={message.charts}
                />
              ) : (
                <div key={message.id} className="space-y-1">
                  <p className="text-xs uppercase tracking-wide text-muted-foreground">
                    You
                  </p>
                  <p className="whitespace-pre-wrap text-sm leading-6">
                    {message.content}
                  </p>
                </div>
              )
            )}

            {liveSteps.length > 0 ? (
              <div className="space-y-2 rounded-lg border border-border/70 px-3 py-2">
                <p className="text-xs uppercase tracking-wide text-muted-foreground">
                  Agents
                </p>
                <ul className="space-y-1 text-sm text-muted-foreground">
                  {liveSteps.map((step) => (
                    <li key={step.name}>
                      <span className="font-medium text-foreground">
                        {step.name}
                      </span>
                      {" · "}
                      {step.status}
                      {step.detail ? ` · ${step.detail}` : ""}
                    </li>
                  ))}
                </ul>
              </div>
            ) : null}

            {streamingText ? (
              <AssistantMessage
                content={streamingText}
                charts={liveCharts}
                streaming
              />
            ) : null}
            <div ref={bottomRef} />
          </div>
        )}
      </div>

      <div className="absolute inset-x-0 bottom-0 z-20 border-t bg-background/95 p-3 backdrop-blur">
        <div className="mx-auto w-full max-w-3xl">
          <PromptComposer
            conversationId={conversationId}
            lockedDocumentId={lockedDocumentId}
            isRunning={isRunning}
            onAsk={handleAsk}
          />
        </div>
      </div>
    </div>
  )
}
