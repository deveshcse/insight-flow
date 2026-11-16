"use client"

import { useAppMutation } from "@/hooks/use-app-mutation"
import { askQuestion } from "@/features/analysis/api/analysis"
import type { AskRequest, AskResponse } from "@/features/analysis/types"

export function useAskQuestion() {
  return useAppMutation<AskResponse, Error, AskRequest>(() => ({
    mutationFn: askQuestion,
  }))
}
