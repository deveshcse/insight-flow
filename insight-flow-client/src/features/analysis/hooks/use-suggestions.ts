"use client"

import { fetchSuggestions } from "@/features/analysis/api/analysis"
import { analysisKeys } from "@/features/analysis/api/query-keys"
import type { SuggestionsResponse } from "@/features/analysis/types"
import { useAppQuery } from "@/hooks/use-app-query"

export function useDocumentSuggestions(documentId: string | null | undefined) {
  return useAppQuery<SuggestionsResponse>(() => ({
    queryKey: analysisKeys.suggestions(documentId || "none"),
    queryFn: () => fetchSuggestions(documentId!),
    enabled: Boolean(documentId),
    staleTime: 5 * 60_000,
  }))
}
