"use client"

import { Button } from "@/components/ui/button"
import { apiErrorMessage } from "@/lib/api-error-message"

type DataSourceQueryErrorProps = {
  error: unknown
  fallback: string
  onRetry?: () => void
}

export function DataSourceQueryError({
  error,
  fallback,
  onRetry,
}: DataSourceQueryErrorProps) {
  return (
    <div className="space-y-3 rounded-xl border border-destructive/30 bg-destructive/5 p-4">
      <p className="text-sm text-destructive">
        {apiErrorMessage(error, fallback)}
      </p>
      {onRetry ? (
        <Button type="button" size="sm" variant="outline" onClick={onRetry}>
          Try again
        </Button>
      ) : null}
    </div>
  )
}
