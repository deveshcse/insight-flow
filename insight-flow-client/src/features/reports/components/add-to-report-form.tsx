"use client"

import { useEffect } from "react"
import { useForm } from "react-hook-form"
import { zodResolver } from "@hookform/resolvers/zod"
import { LoaderCircleIcon } from "lucide-react"

import { Button } from "@/components/ui/button"
import { Field, FieldError } from "@/components/ui/field"
import { Input } from "@/components/ui/input"
import {
  createReportTitleSchema,
  type CreateReportTitleInput,
} from "@/features/reports/schemas"

type AddToReportCreateFormProps = {
  busy: boolean
  showBack?: boolean
  emptyHint?: boolean
  defaultTitle?: string
  onBack?: () => void
  onSubmitTitle: (title: string) => void | Promise<void>
}

export function AddToReportCreateForm({
  busy,
  showBack = false,
  emptyHint = false,
  defaultTitle = "",
  onBack,
  onSubmitTitle,
}: AddToReportCreateFormProps) {
  const form = useForm<CreateReportTitleInput>({
    resolver: zodResolver(createReportTitleSchema),
    defaultValues: { title: defaultTitle },
  })

  useEffect(() => {
    form.reset({ title: defaultTitle })
  }, [defaultTitle, form])

  const onSubmit = form.handleSubmit(async (values) => {
    await onSubmitTitle(values.title)
  })

  return (
    <form onSubmit={onSubmit} className="flex flex-col gap-2">
      {emptyHint ? (
        <p className="text-xs text-muted-foreground">
          No reports yet. Create one to save this chart.
        </p>
      ) : null}
      <Field data-invalid={Boolean(form.formState.errors.title)}>
        <Input
          placeholder="Report title"
          disabled={busy}
          autoFocus
          aria-invalid={Boolean(form.formState.errors.title)}
          {...form.register("title")}
        />
        <FieldError errors={[form.formState.errors.title]} />
      </Field>
      <div className="flex gap-2">
        {showBack && onBack ? (
          <Button
            type="button"
            variant="ghost"
            size="sm"
            className="flex-1"
            disabled={busy}
            onClick={onBack}
          >
            Back
          </Button>
        ) : null}
        <Button
          type="submit"
          size="sm"
          className="flex-1 gap-1.5"
          disabled={busy}
        >
          {busy ? (
            <LoaderCircleIcon className="size-3.5 animate-spin" />
          ) : null}
          {busy ? "Saving…" : "Create & add"}
        </Button>
      </div>
    </form>
  )
}
