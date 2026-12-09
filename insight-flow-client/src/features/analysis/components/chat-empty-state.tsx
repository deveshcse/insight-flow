"use client"

import { SuggestedQuestions } from "@/features/analysis/components/suggested-questions"
import type { SuggestedQuestion } from "@/features/analysis/types"

type ChatEmptyStateProps = {
  hasAttachments: boolean
  starters: SuggestedQuestion[]
  startersLoading: boolean
  disabled: boolean
  onSuggestion: (suggestion: SuggestedQuestion) => void
}

export function ChatEmptyState({
  hasAttachments,
  starters,
  startersLoading,
  disabled,
  onSuggestion,
}: ChatEmptyStateProps) {
  return (
    <div className="flex h-full flex-col items-center justify-center gap-6 px-4">
      <div className="max-w-md text-center">
        <h2 className="text-lg font-semibold tracking-tight">
          Ask anything about your data
        </h2>
        <p className="text-sm text-muted-foreground">
          {hasAttachments
            ? "These are the most useful questions for this file. Click one to run it."
            : "Attach one or more CSVs and we’ll suggest the top questions you can ask."}
        </p>
      </div>
      {hasAttachments ? (
        <div className="w-full max-w-2xl">
          <SuggestedQuestions
            title="Top questions for this file"
            suggestions={starters}
            isLoading={startersLoading}
            disabled={disabled}
            onSelect={onSuggestion}
          />
        </div>
      ) : null}
    </div>
  )
}
