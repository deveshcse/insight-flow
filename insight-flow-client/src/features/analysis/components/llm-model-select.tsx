"use client"

import Link from "next/link"
import { BrainCircuitIcon, SettingsIcon } from "lucide-react"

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
  if (!options.length) {
    return (
      <Tooltip>
        <TooltipTrigger asChild>
          <Button
            type="button"
            variant="ghost"
            size="icon"
            disabled={disabled}
            aria-label="Add an LLM API key in Settings"
            className="text-muted-foreground"
            asChild
          >
            <Link href="/app/settings">
              <SettingsIcon />
            </Link>
          </Button>
        </TooltipTrigger>
        <TooltipContent side="top">
          Add an LLM API key in Settings
        </TooltipContent>
      </Tooltip>
    )
  }

  const selectedId =
    value?.id ||
    (value ? `${value.provider}:${value.model}` : options[0]?.id) ||
    ""
  const selected =
    options.find((option) => option.id === selectedId) || options[0]
  const label = selected?.label || "Model"

  return (
    <DropdownMenu>
      <Tooltip>
        <TooltipTrigger asChild>
          <DropdownMenuTrigger asChild>
            <Button
              type="button"
              variant="ghost"
              size="icon"
              disabled={disabled}
              aria-label={`Model: ${label}`}
              className="text-muted-foreground"
            >
              <BrainCircuitIcon />
            </Button>
          </DropdownMenuTrigger>
        </TooltipTrigger>
        <TooltipContent side="top">{label}</TooltipContent>
      </Tooltip>
      <DropdownMenuContent align="end" side="top" className="min-w-56">
        <DropdownMenuLabel className="text-xs text-muted-foreground">
          Model
        </DropdownMenuLabel>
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
      </DropdownMenuContent>
    </DropdownMenu>
  )
}
