"use client"

import { useState } from "react"

import { Button } from "@/components/ui/button"
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog"
import { Label } from "@/components/ui/label"
import { Textarea } from "@/components/ui/textarea"
import {
  FEEDBACK_REASON_OPTIONS,
  type FeedbackReason,
} from "@/features/feedback/types"
import {
  isDuplicateFeedbackError,
  useSubmitAnswerFeedback,
} from "@/features/feedback/hooks/use-submit-answer-feedback"
import { cn } from "@/lib/utils"

type AnswerFeedbackDialogProps = {
  open: boolean
  onOpenChange: (open: boolean) => void
  conversationId: string
  messageId: string
  question?: string | null
  onSubmitted: () => void
}

export function AnswerFeedbackDialog({
  open,
  onOpenChange,
  conversationId,
  messageId,
  question,
  onSubmitted,
}: AnswerFeedbackDialogProps) {
  const [reason, setReason] = useState<FeedbackReason | null>(null)
  const [reasonText, setReasonText] = useState("")
  const [comment, setComment] = useState("")
  const submit = useSubmitAnswerFeedback()

  const reset = () => {
    setReason(null)
    setReasonText("")
    setComment("")
  }

  const handleOpenChange = (next: boolean) => {
    if (submit.isPending) return
    if (!next) reset()
    onOpenChange(next)
  }

  const canSubmit =
    Boolean(reason) &&
    (reason !== "other" || reasonText.trim().length > 0) &&
    !submit.isPending

  const onSubmit = async () => {
    if (!reason || !canSubmit) return
    try {
      await submit.mutateAsync({
        conversation_id: conversationId,
        message_id: messageId,
        reason,
        reason_text: reasonText.trim() || null,
        comment: comment.trim() || null,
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
  }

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

        <div className="flex flex-col gap-4">
          <div className="flex flex-col gap-2">
            <Label>Reason</Label>
            <div className="flex flex-wrap gap-2">
              {FEEDBACK_REASON_OPTIONS.map((option) => {
                const selected = reason === option.value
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
                    onClick={() => setReason(option.value)}
                  >
                    {option.label}
                  </button>
                )
              })}
            </div>
          </div>

          {reason === "other" ? (
            <div className="flex flex-col gap-2">
              <Label htmlFor="feedback-reason-text">Describe the issue</Label>
              <Textarea
                id="feedback-reason-text"
                value={reasonText}
                onChange={(event) => setReasonText(event.target.value)}
                maxLength={500}
                rows={2}
                placeholder="What should we look at?"
              />
            </div>
          ) : null}

          <div className="flex flex-col gap-2">
            <Label htmlFor="feedback-comment">
              Comment <span className="text-muted-foreground">(optional)</span>
            </Label>
            <Textarea
              id="feedback-comment"
              value={comment}
              onChange={(event) => setComment(event.target.value)}
              maxLength={2000}
              rows={3}
              placeholder="Anything else that would help"
            />
          </div>
        </div>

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
            type="button"
            disabled={!canSubmit}
            onClick={() => void onSubmit()}
          >
            {submit.isPending ? "Sending…" : "Submit"}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
