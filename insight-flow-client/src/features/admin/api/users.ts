import { apiClient } from "@/lib/api-client"

import type { AdminUserListResponse } from "@/features/admin/types"

export async function listAdminUsers(): Promise<AdminUserListResponse> {
  const { data } = await apiClient.get<AdminUserListResponse>("/admin/users")
  return data
}
