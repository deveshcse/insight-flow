"use client"

import { useQuery } from "@tanstack/react-query"

import { getSharedConversation } from "@/features/analysis/api/analysis"
import { analysisKeys } from "@/features/analysis/api/query-keys"
import type { SharedConversationDetail } from "@/features/analysis/types"

export function useSharedConversation(token: string | null) {
  return useQuery<SharedConversationDetail>({
    queryKey: analysisKeys.sharedConversation(token || "none"),
    queryFn: () => getSharedConversation(token!),
    enabled: Boolean(token),
    staleTime: 15_000,
    retry: false,
  })
}
