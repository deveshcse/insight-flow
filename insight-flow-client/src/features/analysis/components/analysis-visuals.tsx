"use client"

import { ChartBody } from "@/features/analysis/components/analysis-chart-body"
import type { ChartSpec } from "@/features/analysis/types"
import { AddToReportMenu } from "@/features/reports/components/add-to-report-menu"
import { cn } from "@/lib/utils"

type AnalysisVisualsProps = {
  charts?: ChartSpec[]
  className?: string
  question?: string | null
  conversationId?: string | null
  messageId?: string | null
  explorerCode?: string | null
  documentId?: string | null
  documentName?: string | null
  enableAddToReport?: boolean
}

export function AnalysisVisuals({
  charts = [],
  className,
  question,
  conversationId,
  messageId,
  explorerCode,
  documentId,
  documentName,
  enableAddToReport = false,
}: AnalysisVisualsProps) {
  if (!charts.length) return null

  return (
    <div className={cn("flex flex-col gap-4", className)}>
      {charts.map((chart, index) => (
        <ChartCard
          key={chart.id || `${chart.type}-${chart.title || index}`}
          chart={chart}
          question={question}
          conversationId={conversationId}
          messageId={messageId}
          explorerCode={explorerCode}
          documentId={documentId}
          documentName={documentName}
          enableAddToReport={enableAddToReport}
        />
      ))}
    </div>
  )
}

function ChartCard({
  chart,
  question,
  conversationId,
  messageId,
  explorerCode,
  documentId,
  documentName,
  enableAddToReport,
}: {
  chart: ChartSpec
  question?: string | null
  conversationId?: string | null
  messageId?: string | null
  explorerCode?: string | null
  documentId?: string | null
  documentName?: string | null
  enableAddToReport?: boolean
}) {
  return (
    <div className="rounded-xl border border-border/70 bg-background p-4 md:p-5">
      <div className="mb-4 flex items-start justify-between gap-2">
        {chart.title ? (
          <p className="text-sm font-medium leading-snug text-foreground md:text-base">
            {chart.title}
          </p>
        ) : (
          <span />
        )}
        {enableAddToReport ? (
          <AddToReportMenu
            chart={chart}
            question={question}
            conversationId={conversationId}
            messageId={messageId}
            explorerCode={explorerCode}
            documentId={documentId}
            documentName={documentName}
          />
        ) : null}
      </div>
      <ChartBody chart={chart} />
    </div>
  )
}
