"use client"

import { memo } from "react"

import { PromptComposer } from "@/components/prompt-composer"
import { AskRetryBanner } from "@/features/analysis/components/ask-retry-banner"
import { SuggestedQuestions } from "@/features/analysis/components/suggested-questions"
import type { LlmChoice } from "@/features/analysis/lib/llm-preference"
import type { LlmOption, SuggestedQuestion } from "@/features/analysis/types"
import type { Document } from "@/features/documents/types"

type ChatComposerDockProps = {
  conversationId: string | null
  attachedDocuments: Document[]
  isBusy: boolean
  statusLabel: string | null
  llmOptions: LlmOption[]
  llmChoice: LlmChoice | null
  canRetry: boolean
  retryQuestion: string | null
  error: string | null
  showStarterChips: boolean
  starters: SuggestedQuestion[]
  attachmentsLocked?: boolean
  onLlmChange: (choice: LlmChoice) => void
  onDocumentsChange: (documents: Document[]) => void
  onAsk: (payload: {
    question: string
    documents: Document[]
  }) => Promise<void> | void
  onStop: () => void
  onRetry: () => void
  onDismissRetry: () => void
  onSuggestion: (suggestion: SuggestedQuestion) => void
}

/** Isolated from streaming pane so token updates do not re-render the composer. */
export const ChatComposerDock = memo(function ChatComposerDock({
  conversationId,
  attachedDocuments,
  isBusy,
  statusLabel,
  llmOptions,
  llmChoice,
  canRetry,
  retryQuestion,
  error,
  showStarterChips,
  starters,
  attachmentsLocked = false,
  onLlmChange,
  onDocumentsChange,
  onAsk,
  onStop,
  onRetry,
  onDismissRetry,
  onSuggestion,
}: ChatComposerDockProps) {
  return (
    <div className="absolute inset-x-0 bottom-0 z-20 border-t bg-background/95 p-3 backdrop-blur">
      <div className="mx-auto flex w-full max-w-3xl flex-col gap-2">
        {canRetry && retryQuestion ? (
          <AskRetryBanner
            question={retryQuestion}
            error={error}
            busy={isBusy}
            onRetry={onRetry}
            onDismiss={onDismissRetry}
          />
        ) : null}
        {showStarterChips && starters.length > 0 ? (
          <SuggestedQuestions
            title="Or try one of these"
            suggestions={starters.slice(0, 3)}
            disabled={isBusy}
            onSelect={onSuggestion}
          />
        ) : null}
        <PromptComposer
          conversationId={conversationId}
          attachedDocuments={attachedDocuments}
          isRunning={isBusy}
          statusLabel={statusLabel}
          llmOptions={llmOptions}
          llmChoice={llmChoice}
          attachmentsLocked={attachmentsLocked}
          onLlmChange={onLlmChange}
          onDocumentsChange={onDocumentsChange}
          onAsk={onAsk}
          onStop={onStop}
        />
      </div>
    </div>
  )
})
