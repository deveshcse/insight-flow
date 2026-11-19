"use client"

import { useState } from "react"
import { toast } from "sonner"

import { Button } from "@/components/ui/button"
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog"
import { Label } from "@/components/ui/label"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import { Spinner } from "@/components/ui/spinner"
import { exportReportPdf } from "@/features/reports/lib/export-report-pdf"

export type ReportExportFormat = "pdf"

type ExportReportDialogProps = {
  reportId: string
  reportTitle: string
  open: boolean
  onOpenChange: (open: boolean) => void
}

export function ExportReportDialog({
  reportId,
  reportTitle,
  open,
  onOpenChange,
}: ExportReportDialogProps) {
  const [format, setFormat] = useState<ReportExportFormat>("pdf")
  const [exporting, setExporting] = useState(false)

  const handleOpenChange = (nextOpen: boolean) => {
    if (exporting) return
    if (!nextOpen) setFormat("pdf")
    onOpenChange(nextOpen)
  }

  const onExport = async () => {
    setExporting(true)
    try {
      if (format === "pdf") {
        await exportReportPdf(reportId)
      }
      toast.success("Report exported")
      handleOpenChange(false)
    } catch (error) {
      const detail =
        error instanceof Error && error.message
          ? error.message
          : "Could not export report"
      console.error("Report export failed", error)
      toast.error(detail)
    } finally {
      setExporting(false)
    }
  }

  return (
    <Dialog open={open} onOpenChange={handleOpenChange}>
      <DialogContent showCloseButton={!exporting}>
        <DialogHeader>
          <DialogTitle>Export report</DialogTitle>
          <DialogDescription>
            Download{" "}
            <span className="font-medium text-foreground">{reportTitle}</span>{" "}
            in the format you choose.
          </DialogDescription>
        </DialogHeader>
        <div className="grid gap-2">
          <Label htmlFor={`export-format-${reportId}`}>Format</Label>
          <Select
            value={format}
            onValueChange={(value) =>
              setFormat(value as ReportExportFormat)
            }
            disabled={exporting}
          >
            <SelectTrigger
              id={`export-format-${reportId}`}
              className="w-full"
            >
              <SelectValue placeholder="Choose format" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="pdf">PDF</SelectItem>
            </SelectContent>
          </Select>
        </div>
        <DialogFooter>
          <Button
            type="button"
            variant="outline"
            disabled={exporting}
            onClick={() => handleOpenChange(false)}
          >
            Cancel
          </Button>
          <Button
            type="button"
            disabled={exporting}
            aria-busy={exporting}
            className="relative"
            onClick={() => void onExport()}
          >
            <span className={exporting ? "invisible" : undefined}>Export</span>
            {exporting ? (
              <Spinner
                aria-hidden
              />
            ) : null}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
