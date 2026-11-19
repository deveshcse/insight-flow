"use client"

import { useState } from "react"
import Link from "next/link"
import { useRouter } from "next/navigation"
import { FilePlus2Icon, LoaderCircleIcon, PlusIcon } from "lucide-react"
import { toast } from "sonner"

import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import {
  Popover,
  PopoverContent,
  PopoverTrigger,
} from "@/components/ui/popover"
import type { ChartSpec } from "@/features/analysis/types"
import { ReportLoading } from "@/features/reports/components/report-loading"
import {
  useReportMutations,
  useReports,
} from "@/features/reports/hooks/use-reports"
import { resolveChartReportTitle } from "@/features/reports/lib/title"

type AddToReportMenuProps = {
  chart: ChartSpec
  question?: string | null
  conversationId?: string | null
  messageId?: string | null
  disabled?: boolean
}

export function AddToReportMenu({
  chart,
  question,
  conversationId,
  messageId,
  disabled = false,
}: AddToReportMenuProps) {
  const router = useRouter()
  const [open, setOpen] = useState(false)
  const [creating, setCreating] = useState(false)
  const [newTitle, setNewTitle] = useState("")
  const [pendingReportId, setPendingReportId] = useState<string | null>(null)
  const { data: reports = [], isLoading } = useReports(open)
  const { create, addItem } = useReportMutations()

  const busy = create.isPending || addItem.isPending

  const addTo = async (reportId: string, reportTitle: string) => {
    setPendingReportId(reportId)
    try {
      await addItem.mutateAsync({
        reportId,
        payload: {
          title: resolveChartReportTitle(chart, question),
          question: question || null,
          chart,
          conversation_id: conversationId || null,
          message_id: messageId || null,
        },
      })
      toast.success(`Added to ${reportTitle}`, {
        action: {
          label: "Open",
          onClick: () => {
            router.push(`/app/reports/${reportId}`)
          },
        },
      })
      setOpen(false)
      setCreating(false)
      setNewTitle("")
    } catch {
      toast.error("Could not add chart to report")
    } finally {
      setPendingReportId(null)
    }
  }

  const createAndAdd = async () => {
    const title =
      newTitle.trim() ||
      resolveChartReportTitle(chart, question) ||
      "Untitled report"
    try {
      const report = await create.mutateAsync({ title })
      await addTo(report.id, report.title)
    } catch {
      toast.error("Could not create report")
    }
  }

  return (
    <Popover
      open={open}
      onOpenChange={(next) => {
        if (busy) return
        setOpen(next)
        if (!next) {
          setCreating(false)
          setNewTitle("")
          setPendingReportId(null)
        }
      }}
    >
      <PopoverTrigger asChild>
        <Button
          type="button"
          variant="outline"
          size="sm"
          className="h-7 shrink-0 gap-1.5 text-xs"
          disabled={disabled || busy}
        >
          {busy ? (
            <LoaderCircleIcon className="size-3.5 animate-spin" />
          ) : (
            <FilePlus2Icon className="size-3.5" />
          )}
          {busy ? "Saving…" : "Add to Report"}
        </Button>
      </PopoverTrigger>
      <PopoverContent align="end" className="w-72 gap-2 p-3">
        <p className="text-xs font-medium text-foreground">Add to report</p>
        {isLoading ? (
          <ReportLoading label="Loading reports…" size="sm" className="py-3" />
        ) : creating || reports.length === 0 ? (
          <div className="flex flex-col gap-2">
            {reports.length === 0 ? (
              <p className="text-xs text-muted-foreground">
                No reports yet. Create one to save this chart.
              </p>
            ) : null}
            <Input
              value={newTitle}
              onChange={(event) => setNewTitle(event.target.value)}
              placeholder="Report title"
              disabled={busy}
              autoFocus
            />
            <div className="flex gap-2">
              {reports.length > 0 ? (
                <Button
                  type="button"
                  variant="ghost"
                  size="sm"
                  className="flex-1"
                  disabled={busy}
                  onClick={() => setCreating(false)}
                >
                  Back
                </Button>
              ) : null}
              <Button
                type="button"
                size="sm"
                className="flex-1 gap-1.5"
                disabled={busy}
                onClick={() => void createAndAdd()}
              >
                {busy ? (
                  <LoaderCircleIcon className="size-3.5 animate-spin" />
                ) : null}
                {busy ? "Saving…" : "Create & add"}
              </Button>
            </div>
          </div>
        ) : (
          <div className="flex max-h-56 flex-col gap-1 overflow-y-auto">
            {reports.map((report) => {
              const rowBusy = pendingReportId === report.id
              return (
                <button
                  key={report.id}
                  type="button"
                  disabled={busy}
                  className="flex items-center gap-2 rounded-md px-2 py-1.5 text-left text-xs hover:bg-muted disabled:opacity-50"
                  onClick={() => void addTo(report.id, report.title)}
                >
                  {rowBusy ? (
                    <LoaderCircleIcon className="size-3.5 shrink-0 animate-spin" />
                  ) : null}
                  <span className="min-w-0 truncate font-medium">
                    {report.title}
                  </span>
                </button>
              )
            })}
            <Button
              type="button"
              variant="ghost"
              size="sm"
              className="mt-1 justify-start gap-1.5"
              disabled={busy}
              onClick={() => {
                setCreating(true)
                setNewTitle(resolveChartReportTitle(chart, question))
              }}
            >
              <PlusIcon className="size-3.5" />
              Create new report
            </Button>
            <Link
              href="/app/reports"
              className="px-2 pt-1 text-[11px] text-muted-foreground underline-offset-2 hover:underline"
              onClick={() => setOpen(false)}
            >
              Manage reports
            </Link>
          </div>
        )}
      </PopoverContent>
    </Popover>
  )
}
