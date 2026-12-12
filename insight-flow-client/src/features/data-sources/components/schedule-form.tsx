"use client"

import { useForm } from "react-hook-form"
import { zodResolver } from "@hookform/resolvers/zod"
import { toast } from "sonner"

import { Button } from "@/components/ui/button"
import { Field, FieldError, FieldGroup, FieldLabel } from "@/components/ui/field"
import { Input } from "@/components/ui/input"
import {
  useCreateSchedule,
  useSuggestQuestions,
} from "@/features/data-sources/hooks/use-data-sources"
import {
  questionsFromText,
  scheduleFormSchema,
  type ScheduleFormInput,
} from "@/features/data-sources/schemas"

type ScheduleFormProps = { dataSourceId: string }

const DEFAULTS: ScheduleFormInput = {
  name: "Weekly digest",
  frequency: "weekly",
  time_utc: "09:00",
  weekday: 0,
  day_of_month: 1,
  questions_text: "",
}

export function ScheduleForm({ dataSourceId }: ScheduleFormProps) {
  const createSchedule = useCreateSchedule(dataSourceId)
  const suggest = useSuggestQuestions(dataSourceId)
  const form = useForm<ScheduleFormInput>({
    resolver: zodResolver(scheduleFormSchema),
    defaultValues: DEFAULTS,
  })
  const frequency = form.watch("frequency")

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
        questions: questionsFromText(values.questions_text),
      },
      {
        onSuccess: () => {
          toast.success("Schedule created")
          form.reset({
            ...DEFAULTS,
            questions_text: "",
          })
        },
        onError: () => toast.error("Could not create schedule"),
      }
    )
  })

  return (
    <form onSubmit={onSubmit} className="grid gap-3">
      <FieldGroup>
        <Field data-invalid={Boolean(form.formState.errors.name)}>
          <FieldLabel htmlFor="sched-name">Name</FieldLabel>
          <Input id="sched-name" aria-invalid={Boolean(form.formState.errors.name)} {...form.register("name")} />
          <FieldError errors={[form.formState.errors.name]} />
        </Field>

        <Field data-invalid={Boolean(form.formState.errors.frequency)}>
          <FieldLabel htmlFor="freq">Frequency</FieldLabel>
          <select
            id="freq"
            className="h-9 rounded-md border border-input bg-background px-3 text-sm"
            aria-invalid={Boolean(form.formState.errors.frequency)}
            {...form.register("frequency")}
          >
            <option value="daily">Daily</option>
            <option value="weekly">Weekly</option>
            <option value="monthly">Monthly</option>
          </select>
          <FieldError errors={[form.formState.errors.frequency]} />
        </Field>

        <Field data-invalid={Boolean(form.formState.errors.time_utc)}>
          <FieldLabel htmlFor="time">Time (UTC HH:MM)</FieldLabel>
          <Input
            id="time"
            placeholder="09:00"
            aria-invalid={Boolean(form.formState.errors.time_utc)}
            {...form.register("time_utc")}
          />
          <FieldError errors={[form.formState.errors.time_utc]} />
        </Field>

        {frequency === "weekly" ? (
          <Field data-invalid={Boolean(form.formState.errors.weekday)}>
            <FieldLabel htmlFor="weekday">Weekday (0=Mon … 6=Sun)</FieldLabel>
            <Input
              id="weekday"
              type="number"
              min={0}
              max={6}
              aria-invalid={Boolean(form.formState.errors.weekday)}
              {...form.register("weekday", { valueAsNumber: true })}
            />
            <FieldError errors={[form.formState.errors.weekday]} />
          </Field>
        ) : null}

        {frequency === "monthly" ? (
          <Field data-invalid={Boolean(form.formState.errors.day_of_month)}>
            <FieldLabel htmlFor="dom">Day of month (1–28)</FieldLabel>
            <Input
              id="dom"
              type="number"
              min={1}
              max={28}
              aria-invalid={Boolean(form.formState.errors.day_of_month)}
              {...form.register("day_of_month", { valueAsNumber: true })}
            />
            <FieldError errors={[form.formState.errors.day_of_month]} />
          </Field>
        ) : null}

        <Field data-invalid={Boolean(form.formState.errors.questions_text)}>
          <div className="flex items-center justify-between gap-2">
            <FieldLabel htmlFor="questions">Questions (one per line)</FieldLabel>
            <Button
              type="button"
              size="sm"
              variant="ghost"
              disabled={suggest.isPending}
              onClick={() =>
                suggest.mutate(undefined, {
                  onSuccess: (data) => {
                    form.setValue("questions_text", data.questions.join("\n"), {
                      shouldValidate: true,
                      shouldDirty: true,
                    })
                    toast.success("Suggested questions added")
                  },
                  onError: () => toast.error("Suggest failed"),
                })
              }
            >
              Suggest
            </Button>
          </div>
          <textarea
            id="questions"
            className="min-h-28 rounded-md border border-input bg-background p-3 text-sm"
            aria-invalid={Boolean(form.formState.errors.questions_text)}
            {...form.register("questions_text")}
          />
          <FieldError errors={[form.formState.errors.questions_text]} />
        </Field>
      </FieldGroup>

      <Button type="submit" disabled={createSchedule.isPending}>
        Create schedule
      </Button>
    </form>
  )
}
