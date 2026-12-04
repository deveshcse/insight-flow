"use client"

import { useCallback, useEffect, useState } from "react"

import { fetchLlmOptions } from "@/features/analysis/api/analysis"
import {
  readLlmPreference,
  writeLlmPreference,
  type LlmChoice,
} from "@/features/analysis/lib/llm-preference"
import type { LlmOption, LlmOptionsResponse } from "@/features/analysis/types"
import { useAuthenticatedQuery } from "@/hooks/use-authenticated-query"
import { analysisKeys } from "@/features/analysis/api/query-keys"

const EMPTY_OPTIONS: LlmOption[] = []

function toChoice(option: LlmOption): LlmChoice {
  return {
    id: option.id,
    provider: option.provider,
    model: option.model,
    label: option.label,
  }
}

function pickInitial(
  data: LlmOptionsResponse | undefined,
  stored: LlmChoice | null
): LlmChoice | null {
  if (!data?.options?.length) return stored
  if (stored) {
    const match = data.options.find(
      (o) =>
        o.id === stored.id ||
        (o.provider === stored.provider && o.model === stored.model)
    )
    if (match) return toChoice(match)
  }
  const fallback =
    data.options.find((o) => o.id === data.default_id) || data.options[0]
  return fallback ? toChoice(fallback) : null
}

export function useLlmOptions() {
  const query = useAuthenticatedQuery(() => ({
    queryKey: analysisKeys.llmOptions(),
    queryFn: fetchLlmOptions,
    staleTime: 5 * 60_000,
  }))

  const [choice, setChoiceState] = useState<LlmChoice | null>(() =>
    readLlmPreference()
  )

  useEffect(() => {
    if (!query.data) return
    const next = pickInitial(query.data, readLlmPreference())
    if (!next) return
    setChoiceState(next)
    writeLlmPreference(next)
  }, [query.data])

  const setChoice = useCallback((next: LlmChoice) => {
    setChoiceState(next)
    writeLlmPreference(next)
  }, [])

  return {
    options: query.data?.options || EMPTY_OPTIONS,
    choice,
    setChoice,
    isLoading: query.isLoading,
  }
}
