"use client"

import { listAdminUsers } from "@/features/admin/api/users"
import { adminKeys } from "@/features/admin/api/query-keys"
import { useAuthenticatedQuery } from "@/hooks/use-authenticated-query"

export function useAdminUsers() {
  return useAuthenticatedQuery(() => ({
    queryKey: adminKeys.users(),
    queryFn: listAdminUsers,
  }))
}
