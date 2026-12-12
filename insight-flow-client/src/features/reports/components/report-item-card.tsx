"use client"

import { ChevronRightIcon, LoaderCircleIcon, Trash2Icon } from "lucide-react"
import { toast } from "sonner"

import { Button } from "@/components/ui/button"
import {
  CodeBlock,
  CodeBlockContent,
  CodeBlockCopyButton,
  CodeBlockHeader,
  CodeBlockTitle,
} from "@/components/ui/code-block"
import {
  Collapsible,
  CollapsibleContent,
  CollapsibleTrigger,
} from "@/components/ui/collapsible"
import { ChartBody } from "@/features/analysis/components/analysis-chart-body"
import { parseCharts } from "@/features/analysis/lib/chart-spec"
import { useReportMutations } from "@/features/reports/hooks/use-reports"
import type { ReportItem } from "@/features/reports/types"

type ReportItemCardProps = {
  reportId: string
  item: ReportItem
  /** Larger chart area for slide/deck mode. */
  presentation?: boolean
}

export function ReportItemCard({
  reportId,
  item,
  presentation = false,
}: ReportItemCardProps) {
  const { removeItem } = useReportMutations()
  const chart = parseCharts([item.chart])[0]
  const removing = removeItem.isPending
  const code = (item.explorer_code || "").trim()
  const codeLanguage =
    item.data_source_id || item.data_source_name ? "sql" : "pandas"

  const remove = () => {
    removeItem.mutate(
      { reportId, itemId: item.id },
      {
        onSuccess: () => toast.success("Removed from report"),
        onError: () => toast.error("Could not remove chart"),
      }
    )
  }

  return (
    <div
      className={
        removing
          ? "rounded-xl border border-border/70 bg-background p-4 opacity-70"
          : "rounded-xl border border-border/70 bg-background p-4"
      }
    >
      <div className="mb-3 flex items-start justify-between gap-2">
        <div className="min-w-0 flex-1">
          {item.question ? (
            <p className="text-base font-semibold leading-6 text-foreground">
              {item.question}
            </p>
          ) : null}
          {item.title ? (
            <p
              className={
                item.question
                  ? "mt-1 text-sm text-muted-foreground"
                  : "text-sm font-medium text-foreground"
              }
            >
              {item.title}
            </p>
          ) : null}
          {item.document_name ? (
            <p className="mt-1 truncate text-xs text-muted-foreground">
              From {item.document_name}
            </p>
          ) : null}
          {item.data_source_name ? (
            <p className="mt-1 truncate text-xs text-muted-foreground">
              From {item.data_source_name}
            </p>
          ) : null}
          {item.answer_markdown ? (
            <p className="mt-2 whitespace-pre-wrap text-sm text-foreground/90">
              {item.answer_markdown}
            </p>
          ) : null}
        </div>
        {presentation ? null : (
          <Button
            type="button"
            variant="ghost"
            size="sm"
            className="h-7 shrink-0 gap-1.5 text-xs text-destructive hover:text-destructive"
            disabled={removing}
            onClick={remove}
          >
            {removing ? (
              <LoaderCircleIcon className="size-3.5 animate-spin" />
            ) : (
              <Trash2Icon className="size-3.5" />
            )}
            {removing ? "Removing…" : "Remove"}
          </Button>
        )}
      </div>
      {chart ? (
        <ChartBody
          chart={chart}
          className={presentation ? "h-[min(28rem,55vh)]" : undefined}
        />
      ) : (
        <p className="text-sm text-muted-foreground">Chart unavailable.</p>
      )}
      {!presentation && code ? (
        <Collapsible className="mt-3">
          <CollapsibleTrigger className="flex items-center gap-1 text-xs font-medium text-muted-foreground hover:text-foreground [&[data-state=open]>svg]:rotate-90">
            <ChevronRightIcon className="size-3.5 transition-transform" />
            Verification code
          </CollapsibleTrigger>
          <CollapsibleContent className="mt-2">
            <CodeBlock size="sm">
              <CodeBlockHeader>
                <CodeBlockTitle>{codeLanguage}</CodeBlockTitle>
                <CodeBlockCopyButton value={code} />
              </CodeBlockHeader>
              <CodeBlockContent wrap>{code}</CodeBlockContent>
            </CodeBlock>
          </CollapsibleContent>
        </Collapsible>
      ) : null}
    </div>
  )
}
