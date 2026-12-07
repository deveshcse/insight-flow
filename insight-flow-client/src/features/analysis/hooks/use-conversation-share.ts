"use client"

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { toast } from "sonner"

import {
  createConversationShare,
  getConversationShareStatus,
  revokeConversationShare,
} from "@/features/analysis/api/analysis"
import { analysisKeys } from "@/features/analysis/api/query-keys"
import { useAuthStore } from "@/features/auth/store"

function absoluteShareUrl(path: string): string {
  if (typeof window !== "undefined" && window.location?.origin) {
    return `${window.location.origin}${path}`
  }
  return path
}

export function useConversationShareStatus(conversationId: string | null) {
  const hasToken = useAuthStore((s) => Boolean(s.accessToken))
  return useQuery({
    queryKey: analysisKeys.conversationShare(conversationId || "none"),
    queryFn: () => getConversationShareStatus(conversationId!),
    enabled: Boolean(conversationId) && hasToken,
    staleTime: 15_000,
  })
}

export function useConversationShareActions(conversationId: string | null) {
  const queryClient = useQueryClient()

  const createShare = useMutation({
    mutationFn: async () => {
      if (!conversationId) throw new Error("No conversation")
      return createConversationShare(conversationId, true)
    },
    onSuccess: async (data) => {
      const url = absoluteShareUrl(data.path)
      try {
        await navigator.clipboard.writeText(url)
        toast.success("Share link copied")
      } catch {
        toast.success("Share link ready", { description: url })
      }
      void queryClient.invalidateQueries({
        queryKey: analysisKeys.conversationShare(conversationId!),
      })
    },
    onError: () => {
      toast.error("Could not create share link")
    },
  })

  const revokeShare = useMutation({
    mutationFn: async () => {
      if (!conversationId) throw new Error("No conversation")
      await revokeConversationShare(conversationId)
    },
    onSuccess: () => {
      toast.success("Share link revoked")
      void queryClient.invalidateQueries({
        queryKey: analysisKeys.conversationShare(conversationId!),
      })
    },
    onError: () => {
      toast.error("Could not revoke share link")
    },
  })

  return { createShare, revokeShare }
}
