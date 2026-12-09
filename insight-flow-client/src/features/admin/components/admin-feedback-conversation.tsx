"use client"

import { Skeleton } from "@/components/ui/skeleton"
import { useAdminConversation } from "@/features/admin/hooks/use-admin-feedback"
import { formatFeedbackWhen } from "@/features/admin/lib/feedback-labels"

type AdminFeedbackConversationProps = {
  conversationId: string
  highlightMessageId: string
}

export function AdminFeedbackConversation({
  conversationId,
  highlightMessageId,
}: AdminFeedbackConversationProps) {
  const { data, isLoading, isError, error } =
    useAdminConversation(conversationId)

  if (isLoading) {
    return (
      <div className="space-y-3">
        {Array.from({ length: 4 }).map((_, index) => (
          <Skeleton key={index} className="h-16 w-full" />
        ))}
      </div>
    )
  }

  if (isError) {
    return (
      <p className="text-sm text-destructive">
        {error instanceof Error
          ? error.message
          : "Failed to load conversation"}
      </p>
    )
  }

  const messages = data?.messages ?? []

  return (
    <div className="flex flex-col gap-3">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h2 className="text-sm font-medium">Full conversation</h2>
        <p className="text-xs text-muted-foreground">
          {data?.title || "Untitled"} · {messages.length} message
          {messages.length === 1 ? "" : "s"}
        </p>
      </div>
      {messages.length === 0 ? (
        <p className="text-sm text-muted-foreground">No messages</p>
      ) : (
        <div className="flex flex-col gap-2">
          {messages.map((message) => {
            const isTarget = message.id === highlightMessageId
            return (
              <div
                key={message.id}
                className={
                  isTarget
                    ? "rounded-lg border border-foreground/30 bg-muted/40 p-3"
                    : "rounded-lg border bg-background p-3"
                }
              >
                <div className="mb-1.5 flex items-center justify-between gap-2">
                  <span className="text-xs font-medium capitalize">
                    {message.role}
                    {isTarget ? " · flagged answer" : ""}
                  </span>
                  <span className="text-[11px] text-muted-foreground">
                    {formatFeedbackWhen(message.created_at)}
                  </span>
                </div>
                <p className="whitespace-pre-wrap text-sm leading-6">
                  {message.content || "—"}
                </p>
                {isTarget && message.role === "assistant" ? (
                  <p className="mt-2 text-[11px] text-muted-foreground">
                    Charts and verification code are shown above.
                  </p>
                ) : null}
              </div>
            )
          })}
        </div>
      )}
    </div>
  )
}
