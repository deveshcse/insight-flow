"use client"

import { ChevronDownIcon } from "lucide-react"

import { Button } from "@/components/ui/button"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuRadioGroup,
  DropdownMenuRadioItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import { usePatchAdminFeedbackStatus } from "@/features/admin/hooks/use-admin-feedback"
import { feedbackStatusLabel } from "@/features/admin/lib/feedback-labels"
import {
  FEEDBACK_STATUS_OPTIONS,
  type FeedbackStatus,
} from "@/features/feedback/types"

type AdminFeedbackStatusMenuProps = {
  feedbackId: string
  status: FeedbackStatus
}

export function AdminFeedbackStatusMenu({
  feedbackId,
  status,
}: AdminFeedbackStatusMenuProps) {
  const patch = usePatchAdminFeedbackStatus(feedbackId)

  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <Button
          type="button"
          variant="outline"
          size="sm"
          className="gap-1.5"
          disabled={patch.isPending}
        >
          {feedbackStatusLabel(status)}
          <ChevronDownIcon className="size-3.5 opacity-70" />
        </Button>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end" className="w-40">
        <DropdownMenuRadioGroup
          value={status}
          onValueChange={(value) => {
            const next = value as FeedbackStatus
            if (next === status) return
            patch.mutate(next)
          }}
        >
          {FEEDBACK_STATUS_OPTIONS.map((option) => (
            <DropdownMenuRadioItem key={option.value} value={option.value}>
              {option.label}
            </DropdownMenuRadioItem>
          ))}
        </DropdownMenuRadioGroup>
      </DropdownMenuContent>
    </DropdownMenu>
  )
}
