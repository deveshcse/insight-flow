"use client"

import { Controller, useForm } from "react-hook-form"
import { zodResolver } from "@hookform/resolvers/zod"

import { Button } from "@/components/ui/button"
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog"
import { Field, FieldError, FieldLabel } from "@/components/ui/field"
import { Textarea } from "@/components/ui/textarea"
import {
  FEEDBACK_REASON_OPTIONS,
} from "@/features/feedback/types"
import {
  isDuplicateFeedbackError,
  useSubmitAnswerFeedback,
} from "@/features/feedback/hooks/use-submit-answer-feedback"
import {
  answerFeedbackSchema,
  type AnswerFeedbackInput,
  type AnswerFeedbackValues,
} from "@/features/feedback/schemas"
import { cn } from "@/lib/utils"

type AnswerFeedbackDialogProps = {
  open: boolean
  onOpenChange: (open: boolean) => void
  conversationId: string
  messageId: string
  question?: string | null
  onSubmitted: () => void
}

const DEFAULTS: AnswerFeedbackInput = {
  reason: null,
  reason_text: "",
  comment: "",
}

export function AnswerFeedbackDialog({
  open,
  onOpenChange,
  conversationId,
  messageId,
  question,
  onSubmitted,
}: AnswerFeedbackDialogProps) {
  const submit = useSubmitAnswerFeedback()
  const form = useForm<AnswerFeedbackInput, unknown, AnswerFeedbackValues>({
    resolver: zodResolver(answerFeedbackSchema),
    defaultValues: DEFAULTS,
  })
  const reason = form.watch("reason")

  const handleOpenChange = (next: boolean) => {
    if (submit.isPending) return
    if (!next) form.reset(DEFAULTS)
    onOpenChange(next)
  }

  const onSubmit = form.handleSubmit(async (values) => {
    try {
      await submit.mutateAsync({
        conversation_id: conversationId,
        message_id: messageId,
        reason: values.reason,
        reason_text: values.reason_text.trim() || null,
        comment: values.comment.trim() || null,
        question_snapshot: question?.trim() || null,
      })
      onSubmitted()
      handleOpenChange(false)
    } catch (error) {
      if (isDuplicateFeedbackError(error)) {
        onSubmitted()
        handleOpenChange(false)
      }
    }
  })

  return (
    <Dialog open={open} onOpenChange={handleOpenChange}>
      <DialogContent className="sm:max-w-2xl">
        <DialogHeader>
          <DialogTitle>Send feedback</DialogTitle>
          <DialogDescription>
            Tell us what went wrong with this answer. This helps improve
            InsightFlow.
          </DialogDescription>
        </DialogHeader>

        <form id="answer-feedback-form" onSubmit={onSubmit} className="flex flex-col gap-4">
          <Field data-invalid={Boolean(form.formState.errors.reason)}>
            <FieldLabel>Reason</FieldLabel>
            <Controller
              control={form.control}
              name="reason"
              render={({ field }) => (
                <div className="flex flex-wrap gap-2">
                  {FEEDBACK_REASON_OPTIONS.map((option) => {
                    const selected = field.value === option.value
                    return (
                      <button
                        key={option.value}
                        type="button"
                        className={cn(
                          "rounded-md border px-2.5 py-1.5 text-xs transition-colors",
                          selected
                            ? "border-foreground bg-foreground text-background"
                            : "border-border bg-background hover:bg-muted"
                        )}
                        onClick={() => field.onChange(option.value)}
                      >
                        {option.label}
                      </button>
                    )
                  })}
                </div>
              )}
            />
            <FieldError errors={[form.formState.errors.reason]} />
          </Field>

          {reason === "other" ? (
            <Field data-invalid={Boolean(form.formState.errors.reason_text)}>
              <FieldLabel htmlFor="feedback-reason-text">
                Describe the issue
              </FieldLabel>
              <Textarea
                id="feedback-reason-text"
                maxLength={500}
                rows={2}
                placeholder="What should we look at?"
                aria-invalid={Boolean(form.formState.errors.reason_text)}
                {...form.register("reason_text")}
              />
              <FieldError errors={[form.formState.errors.reason_text]} />
            </Field>
          ) : null}

          <Field data-invalid={Boolean(form.formState.errors.comment)}>
            <FieldLabel htmlFor="feedback-comment">
              Comment <span className="text-muted-foreground">(optional)</span>
            </FieldLabel>
            <Textarea
              id="feedback-comment"
              maxLength={2000}
              rows={3}
              placeholder="Anything else that would help"
              aria-invalid={Boolean(form.formState.errors.comment)}
              {...form.register("comment")}
            />
            <FieldError errors={[form.formState.errors.comment]} />
          </Field>
        </form>

        <DialogFooter>
          <Button
            type="button"
            variant="outline"
            disabled={submit.isPending}
            onClick={() => handleOpenChange(false)}
          >
            Cancel
          </Button>
          <Button
            type="submit"
            form="answer-feedback-form"
            disabled={submit.isPending}
          >
            {submit.isPending ? "Sending…" : "Submit"}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
