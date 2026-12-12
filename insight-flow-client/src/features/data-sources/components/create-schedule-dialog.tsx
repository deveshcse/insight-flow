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
  useCreateSchedule,
  useSuggestQuestions,
} from "@/features/data-sources/hooks/use-data-sources"
import {
  mergeSuggestedQuestions,
  scheduleFormSchema,
  scheduleQuestionsPayload,
  type ScheduleFormInput,
} from "@/features/data-sources/schemas"
import { apiErrorMessage } from "@/lib/api-error-message"

const DEFAULTS: ScheduleFormInput = {
  name: "Weekly digest",
  frequency: "weekly",
  time_utc: "09:00",
  weekday: 0,
  day_of_month: 1,
  questions: [{ text: "" }],
}

const FORM_ID = "create-schedule-form"

type CreateScheduleDialogProps = {
  dataSourceId: string
  open: boolean
  onOpenChange: (open: boolean) => void
}

export function CreateScheduleDialog({
  dataSourceId,
  open,
  onOpenChange,
}: CreateScheduleDialogProps) {
  const createSchedule = useCreateSchedule(dataSourceId)
  const suggest = useSuggestQuestions(dataSourceId)
  const form = useForm<ScheduleFormInput>({
    resolver: zodResolver(scheduleFormSchema),
    defaultValues: DEFAULTS,
  })
  const isBusy = createSchedule.isPending || suggest.isPending

  useEffect(() => {
    if (open) form.reset(DEFAULTS)
  }, [open, form])

  const handleOpenChange = (next: boolean) => {
    if (isBusy) return
    onOpenChange(next)
  }

  const onSubmit = form.handleSubmit((values) => {
    createSchedule.mutate(
      {
        name: values.name,
        frequency: values.frequency,
        time_utc: values.time_utc,
        weekday: values.frequency === "weekly" ? values.weekday : null,
        day_of_month:
          values.frequency === "monthly" ? values.day_of_month : null,
        enabled: true,
        questions: scheduleQuestionsPayload(values.questions),
      },
      {
        onSuccess: () => {
          toast.success("Schedule created")
          form.reset(DEFAULTS)
          onOpenChange(false)
        },
        onError: (err) =>
          toast.error(apiErrorMessage(err, "Could not create schedule")),
      }
    )
  })

  const onSuggest = () => {
    suggest.mutate(undefined, {
      onSuccess: (data) => {
        const before = form.getValues("questions")
        const nextQuestions = mergeSuggestedQuestions(
          before,
          data.questions
        )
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
          <DialogTitle>New schedule</DialogTitle>
          <DialogDescription>
            Runs on UTC time and creates a new report each time.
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
          <Button type="submit" form={FORM_ID} disabled={isBusy}>
            {createSchedule.isPending ? (
              <LoaderCircleIcon className="animate-spin" />
            ) : null}
            {createSchedule.isPending ? "Creating…" : "Create schedule"}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
