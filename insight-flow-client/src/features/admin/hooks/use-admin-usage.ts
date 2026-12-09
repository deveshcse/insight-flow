"use client"

import {
  getAdminUsageSummary,
  listAdminUsageRuns,
  listAdminUsageUsers,
} from "@/features/admin/api/usage"
import { adminKeys } from "@/features/admin/api/query-keys"
import { useAuthenticatedQuery } from "@/hooks/use-authenticated-query"

export function useAdminUsageSummary() {
  return useAuthenticatedQuery(() => ({
    queryKey: adminKeys.usageSummary(),
    queryFn: getAdminUsageSummary,
  }))
}

export function useAdminUsageUsers() {
  return useAuthenticatedQuery(() => ({
    queryKey: adminKeys.usageUsers(),
    queryFn: listAdminUsageUsers,
  }))
}

export function useAdminUsageRuns(filters?: {
  userId?: string
  askPath?: string
}) {
  return useAuthenticatedQuery(() => ({
    queryKey: adminKeys.usageRuns(filters),
    queryFn: () =>
      listAdminUsageRuns({
        userId: filters?.userId,
        askPath: filters?.askPath,
        limit: 100,
      }),
  }))
}
