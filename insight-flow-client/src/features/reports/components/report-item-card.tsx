"use client"

import { EyeIcon, EyeOffIcon, Trash2Icon } from "lucide-react"
import { toast } from "sonner"

import { Button } from "@/components/ui/button"
import { ChartBody } from "@/features/analysis/components/analysis-chart-body"
import { parseCharts } from "@/features/analysis/lib/chart-spec"
import { useReportMutations } from "@/features/reports/hooks/use-reports"
import type { ReportItem } from "@/features/reports/types"

type ReportItemCardProps = {
  reportId: string
  item: ReportItem
}

export function ReportItemCard({ reportId, item }: ReportItemCardProps) {
  const { patchItem, removeItem } = useReportMutations()
  const chart = parseCharts([item.chart])[0]

  const toggleQuestion = () => {
    patchItem.mutate(
      {
        reportId,
        itemId: item.id,
        payload: { show_question: !item.show_question },
      },
      {
        onError: () => toast.error("Could not update question visibility"),
      }
    )
  }

  const remove = async () => {
    try {
      await removeItem.mutateAsync({ reportId, itemId: item.id })
      toast.success("Removed from report")
    } catch {
      toast.error("Could not remove chart")
    }
  }

  return (
    <div className="rounded-xl border border-border/70 bg-background p-4">
      <div className="mb-3 flex items-start justify-between gap-2">
        <p className="text-sm font-medium text-foreground">{item.title}</p>
        <div className="flex shrink-0 items-center gap-1">
          {item.question ? (
            <Button
              type="button"
              variant="ghost"
              size="sm"
              className="h-7 gap-1.5 text-xs"
              onClick={toggleQuestion}
              title={
                item.show_question
                  ? "Hide associated question"
                  : "Show associated question"
              }
            >
              {item.show_question ? (
                <EyeOffIcon className="size-3.5" />
              ) : (
                <EyeIcon className="size-3.5" />
              )}
              {item.show_question ? "Hide question" : "Show question"}
            </Button>
          ) : null}
          <Button
            type="button"
            variant="ghost"
            size="sm"
            className="h-7 gap-1.5 text-xs text-destructive hover:text-destructive"
            disabled={removeItem.isPending}
            onClick={() => void remove()}
          >
            <Trash2Icon className="size-3.5" />
            Remove
          </Button>
        </div>
      </div>
      {item.show_question && item.question ? (
        <p className="mb-3 rounded-md bg-muted/50 px-2.5 py-2 text-xs leading-5 text-muted-foreground">
          {item.question}
        </p>
      ) : null}
      {chart ? (
        <ChartBody chart={chart} />
      ) : (
        <p className="text-sm text-muted-foreground">Chart unavailable.</p>
      )}
    </div>
  )
}
