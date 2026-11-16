"use client"

import { useRef } from "react"
import { ArrowRightIcon, PaperclipIcon } from "lucide-react"

import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"

export function PromptComposer() {
  const fileInputRef = useRef<HTMLInputElement>(null)

  return (
    <form
      className="flex w-full items-center gap-2 rounded-xl border border-input bg-background p-2 shadow-xs"
      onSubmit={(event) => event.preventDefault()}
    >
      <input
        ref={fileInputRef}
        type="file"
        className="sr-only"
        tabIndex={-1}
        multiple
      />
      <Button
        type="button"
        variant="ghost"
        size="icon"
        aria-label="Attach file"
        onClick={() => fileInputRef.current?.click()}
      >
        <PaperclipIcon />
      </Button>
      <Input
        type="text"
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
