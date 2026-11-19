"use client"

import { Trash2Icon } from "lucide-react"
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
  const { removeItem } = useReportMutations()
  const chart = parseCharts([item.chart])[0]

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
        </div>
        <Button
          type="button"
          variant="ghost"
          size="sm"
          className="h-7 shrink-0 gap-1.5 text-xs text-destructive hover:text-destructive"
          disabled={removeItem.isPending}
          onClick={() => void remove()}
        >
          <Trash2Icon className="size-3.5" />
          Remove
        </Button>
      </div>
      {chart ? (
        <ChartBody chart={chart} />
      ) : (
        <p className="text-sm text-muted-foreground">Chart unavailable.</p>
      )}
    </div>
  )
}
