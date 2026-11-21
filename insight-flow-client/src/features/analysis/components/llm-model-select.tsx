"use client"

import { BrainCircuitIcon } from "lucide-react"

import { Button } from "@/components/ui/button"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuLabel,
  DropdownMenuRadioGroup,
  DropdownMenuRadioItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import {
  Tooltip,
  TooltipContent,
  TooltipTrigger,
} from "@/components/ui/tooltip"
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
  const selectedId =
    value?.id ||
    (value ? `${value.provider}:${value.model}` : options[0]?.id) ||
    ""
  const selected =
    options.find((option) => option.id === selectedId) || options[0] || null
  const label = selected?.label || value?.label || "Model"

  return (
    <DropdownMenu>
      <Tooltip>
        <TooltipTrigger asChild>
          <DropdownMenuTrigger asChild>
            <Button
              type="button"
              variant="ghost"
              size="sm"
              disabled={disabled}
              aria-label={`Model: ${label}`}
              className="text-muted-foreground max-w-[10.5rem] gap-1.5 px-2"
            >
              <BrainCircuitIcon className="size-4 shrink-0" />
              <span className="truncate text-xs font-medium">{label}</span>
            </Button>
          </DropdownMenuTrigger>
        </TooltipTrigger>
        <TooltipContent side="top">{label}</TooltipContent>
      </Tooltip>
      <DropdownMenuContent align="end" side="top" className="min-w-56">
        <DropdownMenuLabel className="text-xs text-muted-foreground">
          Active model
        </DropdownMenuLabel>
        {options.length ? (
          <DropdownMenuRadioGroup
            value={selectedId}
            onValueChange={(nextId) => {
              const next = options.find((option) => option.id === nextId)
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
              <DropdownMenuRadioItem key={option.id} value={option.id}>
                <span className="truncate">{option.label}</span>
              </DropdownMenuRadioItem>
            ))}
          </DropdownMenuRadioGroup>
        ) : (
          <p className="text-muted-foreground px-2 py-1.5 text-xs">
            No models available yet. Server env defaults or Settings keys unlock
            this list.
          </p>
        )}
      </DropdownMenuContent>
    </DropdownMenu>
  )
}
