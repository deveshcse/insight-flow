"use client"

import { useMutation, useQueryClient } from "@tanstack/react-query"
import { toast } from "sonner"

import {
  getAdminConversation,
  getAdminFeedback,
  listAdminFeedback,
  patchAdminFeedbackStatus,
} from "@/features/admin/api/feedback"
import { adminKeys } from "@/features/admin/api/query-keys"
import type {
  AdminFeedbackRow,
  FeedbackStatus,
} from "@/features/feedback/types"
import { useAuthenticatedQuery } from "@/hooks/use-authenticated-query"

export function useAdminFeedback() {
  return useAuthenticatedQuery(() => ({
    queryKey: adminKeys.feedback(),
    queryFn: listAdminFeedback,
  }))
}

export function useAdminFeedbackDetail(feedbackId: string | null) {
  return useAuthenticatedQuery(() => ({
    queryKey: adminKeys.feedbackDetail(feedbackId || ""),
    queryFn: () => getAdminFeedback(feedbackId!),
    enabled: Boolean(feedbackId),
  }))
}

export function useAdminConversation(conversationId: string | null) {
  return useAuthenticatedQuery(() => ({
    queryKey: adminKeys.conversation(conversationId || ""),
    queryFn: () => getAdminConversation(conversationId!),
    enabled: Boolean(conversationId),
  }))
}

export function usePatchAdminFeedbackStatus(feedbackId: string) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (status: FeedbackStatus) =>
      patchAdminFeedbackStatus(feedbackId, status),
    onSuccess: (row: AdminFeedbackRow) => {
      queryClient.setQueryData(adminKeys.feedbackDetail(feedbackId), row)
      void queryClient.invalidateQueries({ queryKey: adminKeys.feedback() })
      toast.success("Status updated")
    },
    onError: () => {
      toast.error("Could not update status")
    },
  })
}
