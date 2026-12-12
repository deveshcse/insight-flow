"use client"

import { useEffect } from "react"
import { useForm } from "react-hook-form"
import { zodResolver } from "@hookform/resolvers/zod"
import { LoaderCircleIcon } from "lucide-react"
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
import { ScheduleFormFields } from "@/features/data-sources/components/schedule-form-fields"
import {
  useSuggestQuestions,
  useUpdateSchedule,
} from "@/features/data-sources/hooks/use-data-sources"
import {
  mergeSuggestedQuestions,
  scheduleFormSchema,
  type ScheduleFormInput,
} from "@/features/data-sources/schemas"
import {
  buildScheduleWritePayload,
  scheduleToFormInput,
} from "@/features/data-sources/schedule-form-values"
import type { ReportSchedule } from "@/features/data-sources/types"
import { apiErrorMessage } from "@/lib/api-error-message"

const FORM_ID = "edit-schedule-form"

type EditScheduleDialogProps = {
  dataSourceId: string
  schedule: ReportSchedule | null
  open: boolean
  onOpenChange: (open: boolean) => void
}

export function EditScheduleDialog({
  dataSourceId,
  schedule,
  open,
  onOpenChange,
}: EditScheduleDialogProps) {
  const updateSchedule = useUpdateSchedule(dataSourceId)
  const suggest = useSuggestQuestions(dataSourceId)
  const form = useForm<ScheduleFormInput>({
    resolver: zodResolver(scheduleFormSchema),
    defaultValues: schedule
      ? scheduleToFormInput(schedule)
      : {
          name: "",
          frequency: "weekly",
          time_utc: "09:00",
          weekday: 0,
          day_of_month: 1,
          questions: [{ text: "" }],
        },
  })
  const isBusy = updateSchedule.isPending || suggest.isPending

  useEffect(() => {
    if (open && schedule) form.reset(scheduleToFormInput(schedule))
  }, [open, schedule, form])

  const handleOpenChange = (next: boolean) => {
    if (isBusy) return
    onOpenChange(next)
  }

  const onSubmit = form.handleSubmit((values) => {
    if (!schedule) return
    updateSchedule.mutate(
      {
        scheduleId: schedule.id,
        payload: buildScheduleWritePayload(values, schedule.enabled),
      },
      {
        onSuccess: () => {
          toast.success("Schedule updated")
          onOpenChange(false)
        },
        onError: (err) =>
          toast.error(apiErrorMessage(err, "Could not update schedule")),
      }
    )
  })

  const onSuggest = () => {
    suggest.mutate(undefined, {
      onSuccess: (data) => {
        const before = form.getValues("questions")
        const nextQuestions = mergeSuggestedQuestions(before, data.questions)
        form.setValue("questions", nextQuestions, {
          shouldValidate: true,
          shouldDirty: true,
        })
        const added =
          nextQuestions.length -
          before.filter((q) => q.text.trim().length > 0).length
        toast.success(
          added > 0
            ? `Added ${added} suggested question${added === 1 ? "" : "s"}`
            : "No new suggestions to add"
        )
      },
      onError: (err) =>
        toast.error(apiErrorMessage(err, "Suggest failed")),
    })
  }

  return (
    <Dialog open={open} onOpenChange={handleOpenChange}>
      <DialogContent className="flex max-h-[min(90dvh,44rem)] w-full flex-col gap-4 overflow-hidden sm:max-w-2xl">
        <DialogHeader className="shrink-0">
          <DialogTitle>Edit schedule</DialogTitle>
          <DialogDescription>
            Update timing, name, or questions. Next run uses the new settings.
          </DialogDescription>
        </DialogHeader>

        <form
          id={FORM_ID}
          onSubmit={onSubmit}
          className="min-h-0 flex-1 overflow-y-auto overscroll-contain pr-1"
        >
          <ScheduleFormFields
            form={form}
            suggestPending={suggest.isPending}
            onSuggest={onSuggest}
          />
        </form>

        <DialogFooter className="shrink-0">
          <Button
            type="button"
            variant="outline"
            disabled={isBusy}
            onClick={() => handleOpenChange(false)}
          >
            Cancel
          </Button>
          <Button type="submit" form={FORM_ID} disabled={isBusy || !schedule}>
            {updateSchedule.isPending ? (
              <LoaderCircleIcon className="animate-spin" />
            ) : null}
            {updateSchedule.isPending ? "Saving…" : "Save changes"}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
