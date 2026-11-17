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
  ConversationDetail,
  SuggestedQuestion,
} from "@/features/analysis/types"
import { useDocuments } from "@/features/documents/hooks/use-documents"
import type { Document } from "@/features/documents/types"

type ChatShellProps = {
  conversationId?: string | null
  title?: string
}

function documentsFromConversation(
  conversation: ConversationDetail,
  allDocuments: Document[] | undefined
): Document[] {
  const links = conversation.documents || []
  if (!links.length && conversation.document_id) {
    const fallback = (allDocuments || []).find(
      (d) => d.id === conversation.document_id
    )
    return fallback ? [fallback] : []
  }
  if (!links.length) return []
  const byId = new Map((allDocuments || []).map((d) => [d.id, d]))
  return links.map((link) => {
    const full = byId.get(link.id)
    if (full) return full
    return {
      id: link.id,
      filename: link.filename,
      file_type: link.file_type || "csv",
      size_bytes: null,
      profile: null,
      profiled_at: null,
      columns_configured_at: link.columns_configured_at || null,
      columns: [],
      created_at: conversation.created_at,
    }
  })
}

export function ChatShell({
  conversationId = null,
  title = "New chat",
}: ChatShellProps) {
  const router = useRouter()
  // null = use derived conversation attachments; array = user override (incl. empty).
  const [userAttachments, setUserAttachments] = useState<Document[] | null>(
    null
  )
  const [attachmentsConversationId, setAttachmentsConversationId] = useState(
    conversationId
  )
  const { data: conversation, isLoading } = useConversation(conversationId)
  const { data: allDocuments } = useDocuments(Boolean(conversationId))
  const {
    run,
    resolveApproval,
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
    resetLive,
  } = useAguiRun()

  // Reset local attachment override when switching chats (render-time adjust).
  if (conversationId !== attachmentsConversationId) {
    setAttachmentsConversationId(conversationId)
    setUserAttachments(null)
  }

  const derivedAttachments = useMemo(() => {
    if (!conversationId || !conversation) return []
    return documentsFromConversation(conversation, allDocuments)
  }, [conversationId, conversation, allDocuments])

  const attachedDocuments =
    userAttachments !== null
      ? userAttachments
      : conversationId
        ? derivedAttachments
        : []

  const activeDocument = attachedDocuments[0] || null
  const activeDocumentId =
    activeDocument?.id || conversation?.document_id || null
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

  useEffect(() => {
    // Keep HITL state on /app and when navigating into the interrupted chat.
    if (
      pendingApproval &&
      (!conversationId ||
        pendingApproval.conversationId === conversationId)
    ) {
      return
    }
    resetLive()
  }, [conversationId, pendingApproval, resetLive])

  const handleDocumentsChange = useCallback((documents: Document[]) => {
    setUserAttachments(documents)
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
    documents: Document[]
  }) {
    try {
      const documentIds = payload.documents.map((d) => d.id)
      const result = await run({
        question: payload.question,
        documentIds,
        documentId: documentIds[0],
        conversationId,
      })
      if (!result.conversationId) return
      if (result.interrupted) {
        if (!conversationId || result.created) {
          router.push(`/app/c/${result.conversationId}`)
        }
        return
      }
      if (!conversationId || result.created) {
        router.push(`/app/c/${result.conversationId}`)
      } else {
        resetLive()
      }
    } catch {
      // useAguiRun already sets error state; the effect below toasts it.
    }
  }

  async function handleApproval(approved: boolean) {
    try {
      const result = await resolveApproval(approved)
      if (!result?.conversationId) return
      if (!conversationId) {
        router.push(`/app/c/${result.conversationId}`)
      } else if (!approved) {
        resetLive()
      } else {
        resetLive()
      }
    } catch {
      // useAguiRun already sets error state; the effect below toasts it.
    }
  }

  async function handleSuggestion(suggestion: SuggestedQuestion) {
    const configured = attachedDocuments.filter((d) =>
      Boolean(d.columns_configured_at)
    )
    if (!configured.length) {
      toast.error("Attach at least one configured CSV first.")
      return
    }
    await handleAsk({ question: suggestion.question, documents: configured })
  }

  const headerTitle = conversation?.title || title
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
      messages.length > 0 &&
      [...messages].reverse().find((m) => m.role === "assistant")
        ?.nextQuestion) ||
    null

  const starters = starterData?.suggestions || []

  return (
    <div className="relative flex h-full min-h-0 flex-1 flex-col">
      <header className="flex h-14 shrink-0 items-center gap-2 border-b px-4">
        <SidebarTrigger className="-ms-1" />
        <Separator orientation="vertical" className="me-2 h-4" />
        <h1 className="truncate text-sm font-medium">{headerTitle}</h1>
      </header>

      <div className="relative min-h-0 flex-1 overflow-hidden pb-30">
        {isEmpty ? (
          <div className="flex h-full flex-col items-center justify-center gap-6 px-4">
            <div className="max-w-md text-center">
              <h2 className="text-lg font-semibold tracking-tight">
                Ask anything about your data
              </h2>
              <p className="text-sm text-muted-foreground">
                {attachedDocuments.length
                  ? "These are the most useful questions for this file. Click one to run it."
                  : "Attach one or more CSVs and we’ll suggest the top questions you can ask."}
              </p>
            </div>
            {attachedDocuments.length ? (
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
                          pendingApproval={pendingApproval}
                          approvalBusy={isResuming}
                          onApprove={() => void handleApproval(true)}
                          onCancelApproval={() => void handleApproval(false)}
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
            attachedDocuments={attachedDocuments}
            isRunning={isRunning || Boolean(pendingApproval)}
            statusLabel={statusLabel}
            onDocumentsChange={handleDocumentsChange}
            onAsk={handleAsk}
          />
        </div>
      </div>
    </div>
  )
}
