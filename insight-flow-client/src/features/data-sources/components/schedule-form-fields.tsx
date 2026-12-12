"use client"

import type { UseFormReturn } from "react-hook-form"

import { Button } from "@/components/ui/button"
import { Field, FieldError, FieldGroup, FieldLabel } from "@/components/ui/field"
import { Input } from "@/components/ui/input"
import type { ScheduleFormInput } from "@/features/data-sources/schemas"

type ScheduleFormFieldsProps = {
  form: UseFormReturn<ScheduleFormInput>
  suggestPending: boolean
  onSuggest: () => void
}

export function ScheduleFormFields({
  form,
  suggestPending,
  onSuggest,
}: ScheduleFormFieldsProps) {
  const { errors } = form.formState
  const frequency = form.watch("frequency")

  return (
    <FieldGroup className="grid gap-3 sm:grid-cols-2">
      <Field className="sm:col-span-2" data-invalid={Boolean(errors.name)}>
        <FieldLabel htmlFor="sched-name">Name</FieldLabel>
        <Input
          id="sched-name"
          aria-invalid={Boolean(errors.name)}
          {...form.register("name")}
        />
        <FieldError errors={[errors.name]} />
      </Field>

      <Field data-invalid={Boolean(errors.frequency)}>
        <FieldLabel htmlFor="sched-freq">Frequency</FieldLabel>
        <select
          id="sched-freq"
          className="h-9 w-full rounded-md border border-input bg-background px-3 text-sm"
          aria-invalid={Boolean(errors.frequency)}
          {...form.register("frequency")}
        >
          <option value="daily">Daily</option>
          <option value="weekly">Weekly</option>
          <option value="monthly">Monthly</option>
        </select>
        <FieldError errors={[errors.frequency]} />
      </Field>

      <Field data-invalid={Boolean(errors.time_utc)}>
        <FieldLabel htmlFor="sched-time">Time (UTC HH:MM)</FieldLabel>
        <Input
          id="sched-time"
          placeholder="09:00"
          aria-invalid={Boolean(errors.time_utc)}
          {...form.register("time_utc")}
        />
        <FieldError errors={[errors.time_utc]} />
      </Field>

      {frequency === "weekly" ? (
        <Field className="sm:col-span-2" data-invalid={Boolean(errors.weekday)}>
          <FieldLabel htmlFor="sched-weekday">
            Weekday (0=Mon … 6=Sun)
          </FieldLabel>
          <Input
            id="sched-weekday"
            type="number"
            min={0}
            max={6}
            aria-invalid={Boolean(errors.weekday)}
            {...form.register("weekday", { valueAsNumber: true })}
          />
          <FieldError errors={[errors.weekday]} />
        </Field>
      ) : null}

      {frequency === "monthly" ? (
        <Field
          className="sm:col-span-2"
          data-invalid={Boolean(errors.day_of_month)}
        >
          <FieldLabel htmlFor="sched-dom">Day of month (1–28)</FieldLabel>
          <Input
            id="sched-dom"
            type="number"
            min={1}
            max={28}
            aria-invalid={Boolean(errors.day_of_month)}
            {...form.register("day_of_month", { valueAsNumber: true })}
          />
          <FieldError errors={[errors.day_of_month]} />
        </Field>
      ) : null}

      <Field
        className="sm:col-span-2"
        data-invalid={Boolean(errors.questions_text)}
      >
        <div className="flex items-center justify-between gap-2">
          <FieldLabel htmlFor="sched-questions">
            Questions (one per line)
          </FieldLabel>
          <Button
            type="button"
            size="sm"
            variant="ghost"
            disabled={suggestPending}
            onClick={onSuggest}
          >
            {suggestPending ? "Suggesting…" : "Suggest"}
          </Button>
        </div>
        <textarea
          id="sched-questions"
          className="min-h-28 w-full rounded-md border border-input bg-background p-3 text-sm"
          aria-invalid={Boolean(errors.questions_text)}
          {...form.register("questions_text")}
        />
        <FieldError errors={[errors.questions_text]} />
      </Field>
    </FieldGroup>
  )
}
