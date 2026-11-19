"use client"

import { LoaderCircleIcon } from "lucide-react"

import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"

type AddToReportCreateFormProps = {
  newTitle: string
  onTitleChange: (value: string) => void
  busy: boolean
  showBack: boolean
  emptyHint: boolean
  onBack: () => void
  onSubmit: () => void
}

export function AddToReportCreateForm({
  newTitle,
  onTitleChange,
  busy,
  showBack,
  emptyHint,
  onBack,
  onSubmit,
}: AddToReportCreateFormProps) {
  return (
    <div className="flex flex-col gap-2">
      {emptyHint ? (
        <p className="text-xs text-muted-foreground">
          No reports yet. Create one to save this chart.
        </p>
      ) : null}
      <Input
        value={newTitle}
        onChange={(event) => onTitleChange(event.target.value)}
        placeholder="Report title"
        disabled={busy}
        autoFocus
      />
      <div className="flex gap-2">
        {showBack ? (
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
          type="button"
          size="sm"
          className="flex-1 gap-1.5"
          disabled={busy}
          onClick={onSubmit}
        >
          {busy ? (
            <LoaderCircleIcon className="size-3.5 animate-spin" />
          ) : null}
          {busy ? "Saving…" : "Create & add"}
        </Button>
      </div>
    </div>
  )
}
