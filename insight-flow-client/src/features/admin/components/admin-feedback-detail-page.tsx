"use client"

import type { ReactNode } from "react"
import Link from "next/link"
import { ArrowLeftIcon } from "lucide-react"

import { Button } from "@/components/ui/button"
import { SidebarTrigger } from "@/components/ui/sidebar"
import { Skeleton } from "@/components/ui/skeleton"
import { AdminFeedbackAnswerEvidence } from "@/features/admin/components/admin-feedback-answer-evidence"
import { AdminFeedbackConversation } from "@/features/admin/components/admin-feedback-conversation"
import { AdminFeedbackStatusMenu } from "@/features/admin/components/admin-feedback-status-menu"
import { useAdminFeedbackDetail } from "@/features/admin/hooks/use-admin-feedback"
import {
  feedbackReasonLabel,
  formatFeedbackWhen,
} from "@/features/admin/lib/feedback-labels"
import type { FeedbackStatus } from "@/features/feedback/types"

type AdminFeedbackDetailPageProps = {
  feedbackId: string
}

function DetailBlock({
  label,
  children,
}: {
  label: string
  children: ReactNode
}) {
  return (
    <section className="flex flex-col gap-1.5">
      <h2 className="text-xs font-medium tracking-wide text-muted-foreground uppercase">
        {label}
      </h2>
      <div className="rounded-lg border bg-background p-3 text-sm leading-6 whitespace-pre-wrap">
        {children}
      </div>
    </section>
  )
}

export function AdminFeedbackDetailPage({
  feedbackId,
}: AdminFeedbackDetailPageProps) {
  const { data, isLoading, isError, error } =
    useAdminFeedbackDetail(feedbackId)

  return (
    <div className="flex h-full min-h-0 flex-col">
      <header className="flex h-14 shrink-0 items-center gap-2 border-b px-4">
        <SidebarTrigger className="-ml-1" />
        <Button type="button" variant="ghost" size="icon-sm" asChild>
          <Link href="/admin/feedback" aria-label="Back to feedback">
            <ArrowLeftIcon className="size-4" />
          </Link>
        </Button>
        <div className="min-w-0 flex-1">
          <h1 className="truncate text-sm font-medium">Feedback detail</h1>
          <p className="truncate text-xs text-muted-foreground">
            {data
              ? `${data.user_name ?? data.user_email} · ${formatFeedbackWhen(data.created_at)}`
              : "Loading…"}
          </p>
        </div>
        {data ? (
          <AdminFeedbackStatusMenu
            feedbackId={feedbackId}
            status={data.status as FeedbackStatus}
          />
        ) : null}
      </header>

      <div className="min-h-0 flex-1 overflow-auto p-4">
        {isLoading ? (
          <div className="mx-auto flex max-w-3xl flex-col gap-4">
            {Array.from({ length: 5 }).map((_, index) => (
              <Skeleton key={index} className="h-24 w-full" />
            ))}
          </div>
        ) : null}

        {isError ? (
          <p className="text-sm text-destructive">
            {error instanceof Error ? error.message : "Failed to load feedback"}
          </p>
        ) : null}

        {data ? (
          <div className="mx-auto flex max-w-3xl flex-col gap-6">
            <div className="grid gap-3 rounded-lg border bg-background p-3 text-sm sm:grid-cols-2">
              <div>
                <div className="text-xs text-muted-foreground">Reporter</div>
                <div className="font-medium">{data.user_name ?? "—"}</div>
                <div className="text-muted-foreground">{data.user_email}</div>
              </div>
              <div>
                <div className="text-xs text-muted-foreground">Reason</div>
                <div className="font-medium">
                  {feedbackReasonLabel(data.reason)}
                </div>
                {data.reason_text ? (
                  <div className="text-muted-foreground">{data.reason_text}</div>
                ) : null}
              </div>
            </div>

            <DetailBlock label="Comment">
              {data.comment?.trim() || "—"}
            </DetailBlock>
            <DetailBlock label="Question">
              {data.question_snapshot?.trim() || "—"}
            </DetailBlock>
            <DetailBlock label="Answer snapshot">
              {data.answer_snapshot.trim() || "—"}
            </DetailBlock>

            <section className="flex flex-col gap-1.5">
              <h2 className="text-xs font-medium tracking-wide text-muted-foreground uppercase">
                Charts & verification code
              </h2>
              <AdminFeedbackAnswerEvidence
                conversationId={data.conversation_id}
                messageId={data.message_id}
                question={data.question_snapshot}
              />
            </section>

            <AdminFeedbackConversation
              conversationId={data.conversation_id}
              highlightMessageId={data.message_id}
            />
          </div>
        ) : null}
      </div>
    </div>
  )
}
