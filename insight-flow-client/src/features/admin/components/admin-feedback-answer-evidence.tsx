"use client"

import { AnalysisVisuals } from "@/features/analysis/components/analysis-visuals"
import { chartsFromMeta } from "@/features/analysis/lib/chart-spec"
import type { ConversationMessage } from "@/features/analysis/types"
import {
  CodeBlock,
  CodeBlockContent,
  CodeBlockCopyButton,
  CodeBlockHeader,
  CodeBlockTitle,
} from "@/components/ui/code-block"
import { Skeleton } from "@/components/ui/skeleton"
import { useAdminConversation } from "@/features/admin/hooks/use-admin-feedback"

type AdminFeedbackAnswerEvidenceProps = {
  conversationId: string
  messageId: string
  question?: string | null
}

function explorerCodeFromMeta(
  meta: Record<string, unknown> | null | undefined
): string | null {
  if (!meta) return null
  const raw = meta.explorer_code
  if (typeof raw !== "string") return null
  const code = raw.trim()
  return code || null
}

function findFlaggedMessage(
  messages: ConversationMessage[],
  messageId: string
): ConversationMessage | null {
  return messages.find((message) => message.id === messageId) ?? null
}

export function AdminFeedbackAnswerEvidence({
  conversationId,
  messageId,
  question,
}: AdminFeedbackAnswerEvidenceProps) {
  const { data, isLoading, isError, error } =
    useAdminConversation(conversationId)

  if (isLoading) {
    return (
      <div className="space-y-3">
        <Skeleton className="h-40 w-full" />
        <Skeleton className="h-24 w-full" />
      </div>
    )
  }

  if (isError) {
    return (
      <p className="text-sm text-destructive">
        {error instanceof Error
          ? error.message
          : "Failed to load answer charts"}
      </p>
    )
  }

  const flagged = findFlaggedMessage(data?.messages ?? [], messageId)
  if (!flagged) {
    return (
      <p className="text-sm text-muted-foreground">
        Flagged message was not found in the conversation.
      </p>
    )
  }

  const charts = chartsFromMeta(flagged.meta)
  const explorerCode = explorerCodeFromMeta(flagged.meta)

  if (!charts.length && !explorerCode) {
    return (
      <p className="text-sm text-muted-foreground">
        No charts or verification code on this answer.
      </p>
    )
  }

  return (
    <div className="flex flex-col gap-4">
      {charts.length ? (
        <AnalysisVisuals
          charts={charts}
          question={question}
          conversationId={conversationId}
          messageId={messageId}
          explorerCode={explorerCode}
          enableAddToReport={false}
        />
      ) : null}
      {explorerCode ? (
        <CodeBlock size="sm">
          <CodeBlockHeader>
            <CodeBlockTitle>Verification code</CodeBlockTitle>
            <CodeBlockCopyButton value={explorerCode} />
          </CodeBlockHeader>
          <CodeBlockContent wrap>{explorerCode}</CodeBlockContent>
        </CodeBlock>
      ) : null}
    </div>
  )
}
