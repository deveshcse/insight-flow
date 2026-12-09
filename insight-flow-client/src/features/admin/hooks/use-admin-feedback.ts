"use client"

import { listAdminFeedback } from "@/features/admin/api/feedback"
import { adminKeys } from "@/features/admin/api/query-keys"
import { useAuthenticatedQuery } from "@/hooks/use-authenticated-query"

export function useAdminFeedback() {
  return useAuthenticatedQuery(() => ({
    queryKey: adminKeys.feedback(),
    queryFn: listAdminFeedback,
  }))
}
