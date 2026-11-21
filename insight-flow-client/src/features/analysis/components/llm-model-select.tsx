"use client"

import Link from "next/link"
import { BrainCircuitIcon, CheckIcon } from "lucide-react"

import { Button } from "@/components/ui/button"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import {
  Tooltip,
  TooltipContent,
  TooltipTrigger,
} from "@/components/ui/tooltip"
import type { LlmChoice } from "@/features/analysis/lib/llm-preference"
import type { LlmOption } from "@/features/analysis/types"
import { cn } from "cn"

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
  const activeLabel = selected?.label || value?.label || "Choose a model"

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
              aria-label={`Model: ${activeLabel}`}
              className="text-muted-foreground"
            >
              <BrainCircuitIcon />
            </Button>
          </DropdownMenuTrigger>
        </TooltipTrigger>
        <TooltipContent side="top">{activeLabel}</TooltipContent>
      </Tooltip>

      <DropdownMenuContent align="end" side="top" className="min-w-60">
        <DropdownMenuLabel className="text-muted-foreground text-xs font-normal">
          Active
        </DropdownMenuLabel>
        <div className="text-foreground px-2 pb-1.5 text-sm font-medium">
          {options.length ? activeLabel : "None selected"}
        </div>

        <DropdownMenuSeparator />

        <DropdownMenuLabel className="text-muted-foreground text-xs font-normal">
          Available models
        </DropdownMenuLabel>

        {options.length ? (
          options.map((option) => {
            const isActive = option.id === selectedId
            return (
              <DropdownMenuItem
                key={option.id}
                onSelect={() =>
                  onChange({
                    id: option.id,
                    provider: option.provider,
                    model: option.model,
                    label: option.label,
                  })
                }
                className={cn(isActive && "bg-accent")}
              >
                <span className="min-w-0 flex-1 truncate">{option.label}</span>
                {isActive ? (
                  <CheckIcon className="text-foreground size-4 shrink-0" />
                ) : null}
              </DropdownMenuItem>
            )
          })
        ) : (
          <div className="text-muted-foreground space-y-2 px-2 py-1.5 text-xs">
            <p>No models available yet.</p>
            <Link
              href="/app/settings"
              className="text-foreground underline-offset-4 hover:underline"
            >
              Add an API key in Settings
            </Link>
          </div>
        )}
      </DropdownMenuContent>
    </DropdownMenu>
  )
}
