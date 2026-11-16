"use client"

import { AnalysisVisuals } from "@/features/analysis/components/analysis-visuals"
import type { ChartSpec } from "@/features/analysis/types"

type AssistantMessageProps = {
  content: string
  charts?: ChartSpec[]
  streaming?: boolean
}

export function AssistantMessage({
  content,
  charts = [],
  streaming = false,
}: AssistantMessageProps) {
  return (
    <div className="space-y-3">
      <p className="text-xs uppercase tracking-wide text-muted-foreground">
        InsightFlow
      </p>
      {content ? (
        <p className="whitespace-pre-wrap text-sm leading-6">
          {content}
          {streaming ? (
            <span className="ml-0.5 inline-block h-4 w-1 animate-pulse bg-foreground/70 align-middle" />
          ) : null}
        </p>
      ) : null}
      <AnalysisVisuals charts={charts} />
    </div>
  )
}
