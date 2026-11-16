"use client"

import { useRef, useState } from "react"
import { ArrowRightIcon } from "lucide-react"

import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { DocumentAttachmentPicker } from "@/features/documents/components/document-attachment-picker"

function insertMention(value: string, mention: string, caret: number | null) {
  const at = caret ?? value.length
  const before = value.slice(0, at)
  const after = value.slice(at)
  const needsLeadingSpace = before.length > 0 && !/\s$/.test(before)
  const needsTrailingSpace = after.length > 0 && !/^\s/.test(after)
  const token = `${needsLeadingSpace ? " " : ""}${mention}${needsTrailingSpace ? " " : ""}`
  return {
    nextValue: `${before}${token}${after}`,
    nextCaret: before.length + token.length,
  }
}

export function PromptComposer() {
  const [value, setValue] = useState("")
  const inputRef = useRef<HTMLInputElement>(null)

  function handleMention(mention: string) {
    const caret = inputRef.current?.selectionStart ?? value.length
    const { nextValue, nextCaret } = insertMention(value, mention, caret)
    setValue(nextValue)
    requestAnimationFrame(() => {
      inputRef.current?.focus()
      inputRef.current?.setSelectionRange(nextCaret, nextCaret)
    })
  }

  return (
    <form
      className="flex w-full items-center gap-2 rounded-xl border border-input bg-background p-2 shadow-xs"
      onSubmit={(event) => event.preventDefault()}
    >
      <DocumentAttachmentPicker onSelect={handleMention} />
      <Input
        ref={inputRef}
        type="text"
        value={value}
        onChange={(event) => setValue(event.target.value)}
        placeholder="Ask a question or describe what you need…"
        className="border-0 shadow-none focus-visible:ring-0"
        aria-label="Prompt"
      />
      <Button type="submit" size="icon" aria-label="Submit">
        <ArrowRightIcon />
      </Button>
    </form>
  )
}
