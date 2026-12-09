"use client"

import { useState } from "react"
import { CheckIcon, FilePlus2Icon, LoaderCircleIcon } from "lucide-react"

import { Button } from "@/components/ui/button"
import {
  Popover,
  PopoverContent,
  PopoverTrigger,
} from "@/components/ui/popover"
import type { ChartSpec } from "@/features/analysis/types"
import { AddToReportCreateForm } from "@/features/reports/components/add-to-report-form"
import { AddToReportList } from "@/features/reports/components/add-to-report-list"
import { ReportLoading } from "@/features/reports/components/report-loading"
import { useAddChartToReport } from "@/features/reports/hooks/use-add-chart-to-report"

type AddToReportMenuProps = {
  chart: ChartSpec
  question?: string | null
  conversationId?: string | null
  messageId?: string | null
  explorerCode?: string | null
  documentId?: string | null
  documentName?: string | null
  disabled?: boolean
}

export function AddToReportMenu({
  chart,
  question,
  conversationId,
  messageId,
  explorerCode,
  documentId,
  documentName,
  disabled = false,
}: AddToReportMenuProps) {
  const [open, setOpen] = useState(false)
  const [newTitle, setNewTitle] = useState("")
  const {
    reports,
    isLoading,
    busy,
    hasReports,
    chartId,
    isOnAnyReport,
    showAsAdded,
    pendingReportId,
    addTo,
    createAndAdd,
  } = useAddChartToReport({
    chart,
    question,
    conversationId,
    messageId,
    explorerCode,
    documentId,
    documentName,
  })

  if (showAsAdded) {
    return (
      <Button
        type="button"
        variant="outline"
        size="sm"
        className="h-7 shrink-0 gap-1.5 text-xs"
        disabled
        data-tour="add-to-report"
      >
        <CheckIcon className="size-3.5" />
        Added
      </Button>
    )
  }

  return (
    <Popover
      open={open}
      onOpenChange={(next) => {
        if (busy) return
        setOpen(next)
        if (!next) setNewTitle("")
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
          ) : isOnAnyReport ? (
            <CheckIcon className="size-3.5" />
          ) : (
            <FilePlus2Icon className="size-3.5" />
          )}
          {busy ? "Saving…" : isOnAnyReport ? "Added" : "Add to Report"}
        </Button>
      </PopoverTrigger>
      <PopoverContent align="end" className="w-72 gap-2 p-3">
        <p className="text-xs font-medium text-foreground">
          {isOnAnyReport ? "Also add to" : "Add to report"}
        </p>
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
            onSubmit={() => {
              void createAndAdd(newTitle).then((ok) => {
                if (ok) {
                  setOpen(false)
                  setNewTitle("")
                }
              })
            }}
          />
        ) : (
          <AddToReportList
            reports={reports}
            busy={busy}
            pendingReportId={pendingReportId}
            messageId={messageId}
            chartId={chartId}
            onAdd={(reportId, reportTitle) => {
              void addTo(reportId, reportTitle).then((ok) => {
                if (ok) {
                  setOpen(false)
                  setNewTitle("")
                }
              })
            }}
          />
        )}
      </PopoverContent>
    </Popover>
  )
}
