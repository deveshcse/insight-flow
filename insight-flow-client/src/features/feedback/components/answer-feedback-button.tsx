"use client"

import { useState } from "react"
import { MessageSquareWarningIcon } from "lucide-react"

import { Button } from "@/components/ui/button"
import { AnswerFeedbackDialog } from "@/features/feedback/components/answer-feedback-dialog"

type AnswerFeedbackButtonProps = {
  conversationId: string
  messageId: string
  question?: string | null
}

export function AnswerFeedbackButton({
  conversationId,
  messageId,
  question,
}: AnswerFeedbackButtonProps) {
  const [open, setOpen] = useState(false)
  const [submitted, setSubmitted] = useState(false)

  if (submitted) {
    return (
      <span className="text-xs text-muted-foreground">Feedback sent</span>
    )
  }

  return (
    <>
      <Button
        type="button"
        variant="ghost"
        size="sm"
        className="h-7 gap-1.5 px-2 text-xs text-muted-foreground"
        onClick={() => setOpen(true)}
      >
        <MessageSquareWarningIcon className="size-3.5" />
        Feedback
      </Button>
      <AnswerFeedbackDialog
        open={open}
        onOpenChange={setOpen}
        conversationId={conversationId}
        messageId={messageId}
        question={question}
        onSubmitted={() => setSubmitted(true)}
      />
    </>
  )
}
