"use client"

import { LoaderCircleIcon, RotateCcwIcon, XIcon } from "lucide-react"

import { Button } from "@/components/ui/button"

type AskRetryBannerProps = {
  question: string
  error?: string | null
  busy?: boolean
  onRetry: () => void
  onDismiss: () => void
}

export function AskRetryBanner({
  question,
  error,
  busy = false,
  onRetry,
  onDismiss,
}: AskRetryBannerProps) {
  const preview =
    question.length > 100 ? `${question.slice(0, 97)}…` : question

  return (
    <div className="flex items-start gap-2 rounded-lg border border-destructive/30 bg-destructive/5 px-3 py-2 text-sm">
      <div className="min-w-0 flex-1 space-y-1">
        <p className="font-medium text-destructive">
          {error?.trim() || "Analysis failed"}
        </p>
        <p className="truncate text-xs text-muted-foreground">
          Retry: {preview}
        </p>
      </div>
      <div className="flex shrink-0 items-center gap-1">
        <Button
          type="button"
          size="sm"
          variant="outline"
          disabled={busy}
          onClick={onRetry}
        >
          {busy ? (
            <LoaderCircleIcon className="animate-spin" />
          ) : (
            <RotateCcwIcon />
          )}
          Retry
        </Button>
        <Button
          type="button"
          size="icon-sm"
          variant="ghost"
          aria-label="Dismiss retry"
          disabled={busy}
          onClick={onDismiss}
        >
          <XIcon />
        </Button>
      </div>
    </div>
  )
}
