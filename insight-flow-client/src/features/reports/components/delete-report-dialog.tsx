"use client"

import { useEffect, useMemo } from "react"
import { usePathname, useRouter } from "next/navigation"
import { useForm } from "react-hook-form"
import { zodResolver } from "@hookform/resolvers/zod"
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
import { Field, FieldError, FieldLabel } from "@/components/ui/field"
import { Input } from "@/components/ui/input"
import { useReportMutations } from "@/features/reports/hooks/use-reports"
import {
  buildDeleteReportConfirmSchema,
  type DeleteReportConfirmInput,
} from "@/features/reports/schemas"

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
  const deleting = removeReport.isPending
  const schema = useMemo(
    () => buildDeleteReportConfirmSchema(reportTitle),
    [reportTitle]
  )
  const form = useForm<DeleteReportConfirmInput>({
    resolver: zodResolver(schema),
    defaultValues: { confirmation: "" },
  })

  useEffect(() => {
    if (open) form.reset({ confirmation: "" })
  }, [open, form])

  const handleOpenChange = (nextOpen: boolean) => {
    if (deleting) return
    if (!nextOpen) form.reset({ confirmation: "" })
    onOpenChange(nextOpen)
  }

  const onDelete = form.handleSubmit(async () => {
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
  })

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
        <form id={`delete-report-form-${reportId}`} onSubmit={onDelete}>
          <Field data-invalid={Boolean(form.formState.errors.confirmation)}>
            <FieldLabel htmlFor={`delete-report-${reportId}`}>
              Report name
            </FieldLabel>
            <Input
              id={`delete-report-${reportId}`}
              placeholder={reportTitle}
              disabled={deleting}
              autoFocus
              aria-invalid={Boolean(form.formState.errors.confirmation)}
              {...form.register("confirmation")}
            />
            <FieldError errors={[form.formState.errors.confirmation]} />
          </Field>
        </form>
        <AlertDialogFooter>
          <AlertDialogCancel disabled={deleting}>Cancel</AlertDialogCancel>
          <Button
            type="submit"
            form={`delete-report-form-${reportId}`}
            variant="destructive"
            disabled={deleting}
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
