"use client"

import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"

type Props = {
  pageInput: string
  totalPages: number
  isFetching: boolean
  onPageInput: (value: string) => void
  onPageFocus: (focused: boolean) => void
  onJump: (raw: string) => void
}

export function DocumentDataReviewPageJump({
  pageInput,
  totalPages,
  isFetching,
  onPageInput,
  onPageFocus,
  onJump,
}: Props) {
  return (
    <form
      className="flex items-center gap-1.5"
      onSubmit={(event) => {
        event.preventDefault()
        onJump(pageInput)
      }}
    >
      <label htmlFor="data-review-page" className="whitespace-nowrap">
        Page
      </label>
      <Input
        id="data-review-page"
        type="number"
        min={1}
        max={totalPages}
        inputMode="numeric"
        value={pageInput}
        onChange={(event) => onPageInput(event.target.value)}
        onFocus={() => onPageFocus(true)}
        onBlur={() => {
          onPageFocus(false)
          onJump(pageInput)
        }}
        className="h-8 w-16 px-2 text-center tabular-nums"
        aria-label="Go to page"
      />
      <span className="tabular-nums whitespace-nowrap">
        / {totalPages.toLocaleString()}
      </span>
      <Button type="submit" variant="outline" size="sm" disabled={isFetching}>
        Go
      </Button>
    </form>
  )
}
