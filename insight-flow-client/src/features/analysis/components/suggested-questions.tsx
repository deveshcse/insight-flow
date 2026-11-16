"use client"

import { LoaderCircleIcon } from "lucide-react"

import { Button } from "@/components/ui/button"
import type { SuggestedQuestion } from "@/features/analysis/types"

type SuggestedQuestionsProps = {
  title?: string
  suggestions: SuggestedQuestion[]
  isLoading?: boolean
  disabled?: boolean
  onSelect: (suggestion: SuggestedQuestion) => void
}

export function SuggestedQuestions({
  title = "Suggested questions",
  suggestions,
  isLoading = false,
  disabled = false,
  onSelect,
}: SuggestedQuestionsProps) {
  if (!isLoading && suggestions.length === 0) return null

  return (
    <div className="flex w-full flex-col gap-2">
      <p className="text-xs font-medium text-muted-foreground">{title}</p>
      {isLoading ? (
        <div className="flex items-center gap-2 text-sm text-muted-foreground">
          <LoaderCircleIcon className="size-4 animate-spin" />
          <span className="shimmer">Finding useful questions…</span>
        </div>
      ) : (
        <div className="flex flex-wrap gap-2">
          {suggestions.map((item) => (
            <Button
              key={item.question}
              type="button"
              variant="outline"
              size="sm"
              disabled={disabled}
              className="h-auto max-w-full whitespace-normal px-3 py-1.5 text-left text-sm font-normal"
              onClick={() => onSelect(item)}
            >
              <span className="font-medium">{item.label}</span>
              {item.label !== item.question ? (
                <span className="ms-1 text-muted-foreground">
                  · {item.question}
                </span>
              ) : null}
            </Button>
          ))}
        </div>
      )}
    </div>
  )
}
