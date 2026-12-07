"use client"

import { useState } from "react"
import { useRouter } from "next/navigation"
import { FilePlus2Icon, LoaderCircleIcon } from "lucide-react"
import { toast } from "sonner"

import { Button } from "@/components/ui/button"
import {
  Popover,
  PopoverContent,
  PopoverTrigger,
} from "@/components/ui/popover"
import { useShareSession } from "@/features/analysis/share-session"
import type { ChartSpec } from "@/features/analysis/types"
import { AddToReportCreateForm } from "@/features/reports/components/add-to-report-form"
import { ReportLoading } from "@/features/reports/components/report-loading"
import {
  useReportMutations,
  useReports,
} from "@/features/reports/hooks/use-reports"
import {
  useSharedReportMutations,
  useSharedReports,
} from "@/features/reports/hooks/use-share-report-mutations"
import { resolveChartReportTitle } from "@/features/reports/lib/title"

type AddToReportMenuProps = {
  chart: ChartSpec
  question?: string | null
  conversationId?: string | null
  messageId?: string | null
  explorerCode?: string | null
  disabled?: boolean
}

export function AddToReportMenu({
  chart,
  question,
  conversationId,
  messageId,
  explorerCode,
  disabled = false,
}: AddToReportMenuProps) {
  const router = useRouter()
  const share = useShareSession()
  const shareToken = share?.shareToken ?? null
  const [open, setOpen] = useState(false)
  const [newTitle, setNewTitle] = useState("")
  const [pendingReportId, setPendingReportId] = useState<string | null>(null)

  const ownedReports = useReports(open && !shareToken)
  const sharedReports = useSharedReports(shareToken, open && Boolean(shareToken))
  const ownedMutations = useReportMutations()
  const sharedMutations = useSharedReportMutations(shareToken || "")

  const reports = shareToken
    ? sharedReports.data || []
    : ownedReports.data || []
  const isLoading = shareToken
    ? sharedReports.isLoading
    : ownedReports.isLoading
  const create = shareToken ? sharedMutations.create : ownedMutations.create
  const addItem = shareToken ? sharedMutations.addItem : ownedMutations.addItem
  const busy = create.isPending || addItem.isPending
  const hasReports = reports.length > 0

  const addTo = async (reportId: string, reportTitle: string) => {
    setPendingReportId(reportId)
    try {
      await addItem.mutateAsync({
        reportId,
        payload: {
          title: resolveChartReportTitle(chart, question),
          question: question || null,
          chart,
          explorer_code: explorerCode?.trim() || null,
          conversation_id: conversationId || null,
          message_id: messageId || null,
        },
      })
      if (shareToken) {
        toast.success(`Added to ${reportTitle}`)
      } else {
        toast.success(`Added to ${reportTitle}`, {
          action: {
            label: "Open",
            onClick: () => router.push(`/app/reports/${reportId}`),
          },
        })
      }
      setOpen(false)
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
          data-tour="add-to-report"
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
        ) : !hasReports ? (
          <AddToReportCreateForm
            newTitle={newTitle}
            onTitleChange={setNewTitle}
            busy={busy}
            showBack={false}
            emptyHint
            onBack={() => undefined}
            onSubmit={() => void createAndAdd()}
          />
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
          </div>
        )}
      </PopoverContent>
    </Popover>
  )
}
