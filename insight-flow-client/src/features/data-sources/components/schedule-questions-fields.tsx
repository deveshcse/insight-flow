"use client"

import { useFieldArray, type UseFormReturn } from "react-hook-form"
import { PlusIcon, Trash2Icon } from "lucide-react"

import { Button } from "@/components/ui/button"
import { Field, FieldError, FieldLabel } from "@/components/ui/field"
import { Input } from "@/components/ui/input"
import type { ScheduleFormInput } from "@/features/data-sources/schemas"

type ScheduleQuestionsFieldsProps = {
  form: UseFormReturn<ScheduleFormInput>
  suggestPending: boolean
  onSuggest: () => void
}

export function ScheduleQuestionsFields({
  form,
  suggestPending,
  onSuggest,
}: ScheduleQuestionsFieldsProps) {
  const { fields, append, remove } = useFieldArray({
    control: form.control,
    name: "questions",
  })
  const questionsError = form.formState.errors.questions

  return (
    <div className="grid gap-3 sm:col-span-2">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <FieldLabel>Questions</FieldLabel>
        <div className="flex gap-1">
          <Button
            type="button"
            size="sm"
            variant="ghost"
            disabled={suggestPending}
            onClick={onSuggest}
          >
            {suggestPending ? "Suggesting…" : "Suggest"}
          </Button>
          <Button
            type="button"
            size="sm"
            variant="ghost"
            disabled={fields.length >= 20}
            onClick={() => append({ text: "" })}
          >
            <PlusIcon />
            Add
          </Button>
        </div>
      </div>

      {fields.map((field, index) => {
        const fieldError = form.formState.errors.questions?.[index]?.text
        return (
          <Field key={field.id} data-invalid={Boolean(fieldError)}>
            <div className="flex gap-2">
              <Input
                id={`sched-question-${index}`}
                placeholder={`Question ${index + 1}`}
                aria-label={`Question ${index + 1}`}
                aria-invalid={Boolean(fieldError)}
                {...form.register(`questions.${index}.text`)}
              />
              <Button
                type="button"
                size="icon"
                variant="ghost"
                disabled={fields.length <= 1}
                aria-label={`Remove question ${index + 1}`}
                onClick={() => remove(index)}
              >
                <Trash2Icon />
              </Button>
            </div>
            <FieldError errors={[fieldError]} />
          </Field>
        )
      })}

      {typeof questionsError?.message === "string" ||
      typeof questionsError?.root?.message === "string" ? (
        <FieldError
          errors={[
            questionsError.root
              ? { message: questionsError.root.message }
              : { message: questionsError.message },
          ]}
        />
      ) : null}
    </div>
  )
}
