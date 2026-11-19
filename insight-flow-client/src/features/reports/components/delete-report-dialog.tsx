"use client"

import { useState } from "react"
import { usePathname, useRouter } from "next/navigation"
import { LoaderCircleIcon } from "lucide-react"
import { toast } from "sonner"

import {
  AlertDialog,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "@/components/ui/alert-dialog"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { useReportMutations } from "@/features/reports/hooks/use-reports"

type DeleteReportDialogProps = {
  reportId: string
  reportTitle: string
  open: boolean
  onOpenChange: (open: boolean) => void
}

export function DeleteReportDialog({
  reportId,
  reportTitle,
  open,
  onOpenChange,
}: DeleteReportDialogProps) {
  const router = useRouter()
  const pathname = usePathname()
  const { removeReport } = useReportMutations()
  const [typedTitle, setTypedTitle] = useState("")
  const deleting = removeReport.isPending
  const titleMatches = typedTitle.trim() === reportTitle.trim()

  const handleOpenChange = (nextOpen: boolean) => {
    if (deleting) return
    if (!nextOpen) setTypedTitle("")
    onOpenChange(nextOpen)
  }

  const onDelete = async () => {
    if (!titleMatches) return
    try {
      await removeReport.mutateAsync(reportId)
      toast.success("Report deleted")
      handleOpenChange(false)
      if (pathname === `/app/reports/${reportId}`) {
        router.push("/app")
      }
    } catch {
      toast.error("Could not delete report")
    }
  }

  return (
    <AlertDialog open={open} onOpenChange={handleOpenChange}>
      <AlertDialogContent size="default">
        <AlertDialogHeader>
          <AlertDialogTitle>Delete report</AlertDialogTitle>
          <AlertDialogDescription>
            This permanently deletes{" "}
            <span className="font-medium text-foreground">{reportTitle}</span>{" "}
            and all of its charts. Type the report name to confirm.
          </AlertDialogDescription>
        </AlertDialogHeader>
        <div className="grid gap-2">
          <Label htmlFor={`delete-report-${reportId}`}>Report name</Label>
          <Input
            id={`delete-report-${reportId}`}
            value={typedTitle}
            onChange={(event) => setTypedTitle(event.target.value)}
            placeholder={reportTitle}
            disabled={deleting}
            autoFocus
            onKeyDown={(event) => {
              if (event.key === "Enter" && titleMatches && !deleting) {
                event.preventDefault()
                void onDelete()
              }
            }}
          />
        </div>
        <AlertDialogFooter>
          <AlertDialogCancel disabled={deleting}>Cancel</AlertDialogCancel>
          <Button
            type="button"
            variant="destructive"
            disabled={!titleMatches || deleting}
            onClick={() => void onDelete()}
          >
            {deleting ? (
              <LoaderCircleIcon className="size-3.5 animate-spin" />
            ) : null}
            {deleting ? "Deleting…" : "Delete report"}
          </Button>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  )
}
