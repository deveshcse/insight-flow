"use client"

import type { LlmChoice } from "@/features/analysis/lib/llm-preference"
import type { LlmOption } from "@/features/analysis/types"

type LlmModelSelectProps = {
  options: LlmOption[]
  value: LlmChoice | null
  disabled?: boolean
  onChange: (choice: LlmChoice) => void
}

export function LlmModelSelect({
  options,
  value,
  disabled = false,
  onChange,
}: LlmModelSelectProps) {
  if (!options.length) return null

  const selectedId =
    value?.id ||
    (value ? `${value.provider}:${value.model}` : options[0]?.id) ||
    ""

  return (
    <label className="flex min-w-0 items-center gap-2 text-xs text-muted-foreground">
      <span className="shrink-0">Model</span>
      <select
        className="border-input bg-background h-8 min-w-0 max-w-[14rem] flex-1 truncate rounded-md border px-2 text-xs text-foreground disabled:opacity-60"
        value={selectedId}
        disabled={disabled}
        aria-label="LLM model"
        onChange={(event) => {
          const next = options.find((o) => o.id === event.target.value)
          if (!next) return
          onChange({
            id: next.id,
            provider: next.provider,
            model: next.model,
            label: next.label,
          })
        }}
      >
        {options.map((option) => (
          <option key={option.id} value={option.id}>
            {option.label}
          </option>
        ))}
      </select>
    </label>
  )
}
