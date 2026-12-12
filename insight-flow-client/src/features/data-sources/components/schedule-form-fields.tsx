"use client"

import type { UseFormReturn } from "react-hook-form"

import { Field, FieldError, FieldGroup, FieldLabel } from "@/components/ui/field"
import { Input } from "@/components/ui/input"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import { ScheduleQuestionsFields } from "@/features/data-sources/components/schedule-questions-fields"
import type { ScheduleFormInput } from "@/features/data-sources/schemas"

type ScheduleFormFieldsProps = {
  form: UseFormReturn<ScheduleFormInput>
  suggestPending: boolean
  onSuggest: () => void
}

const WEEKDAYS = [
  { value: "0", label: "Monday" },
  { value: "1", label: "Tuesday" },
  { value: "2", label: "Wednesday" },
  { value: "3", label: "Thursday" },
  { value: "4", label: "Friday" },
  { value: "5", label: "Saturday" },
  { value: "6", label: "Sunday" },
] as const

export function ScheduleFormFields({
  form,
  suggestPending,
  onSuggest,
}: ScheduleFormFieldsProps) {
  const { errors } = form.formState
  const frequency = form.watch("frequency")
  const weekday = form.watch("weekday")

  return (
    <FieldGroup className="grid gap-3 p-2 sm:grid-cols-2">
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
        <Select
          value={frequency}
          onValueChange={(value) =>
            form.setValue(
              "frequency",
              value as ScheduleFormInput["frequency"],
              { shouldValidate: true, shouldDirty: true }
            )
          }
        >
          <SelectTrigger
            id="sched-freq"
            className="w-full"
            aria-invalid={Boolean(errors.frequency)}
          >
            <SelectValue placeholder="Choose frequency" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="daily">Daily</SelectItem>
            <SelectItem value="weekly">Weekly</SelectItem>
            <SelectItem value="monthly">Monthly</SelectItem>
          </SelectContent>
        </Select>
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
          <FieldLabel htmlFor="sched-weekday">Weekday</FieldLabel>
          <Select
            value={String(weekday)}
            onValueChange={(value) =>
              form.setValue("weekday", Number(value), {
                shouldValidate: true,
                shouldDirty: true,
              })
            }
          >
            <SelectTrigger
              id="sched-weekday"
              className="w-full"
              aria-invalid={Boolean(errors.weekday)}
            >
              <SelectValue placeholder="Choose weekday" />
            </SelectTrigger>
            <SelectContent>
              {WEEKDAYS.map((day) => (
                <SelectItem key={day.value} value={day.value}>
                  {day.label}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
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

      <ScheduleQuestionsFields
        form={form}
        suggestPending={suggestPending}
        onSuggest={onSuggest}
      />
    </FieldGroup>
  )
}
