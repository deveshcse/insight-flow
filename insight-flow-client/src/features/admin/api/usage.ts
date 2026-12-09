import { apiClient } from "@/lib/api-client"
import type {
  UsageRunListResponse,
  UsageSummaryResponse,
  UsageUserListResponse,
} from "@/features/admin/types"

export async function getAdminUsageSummary(): Promise<UsageSummaryResponse> {
  const { data } = await apiClient.get<UsageSummaryResponse>(
    "/admin/usage/summary"
  )
  return data
}

export async function listAdminUsageUsers(): Promise<UsageUserListResponse> {
  const { data } = await apiClient.get<UsageUserListResponse>(
    "/admin/usage/users"
  )
  return data
}

export async function listAdminUsageRuns(params?: {
  userId?: string
  askPath?: string
  limit?: number
}): Promise<UsageRunListResponse> {
  const { data } = await apiClient.get<UsageRunListResponse>(
    "/admin/usage/runs",
    {
      params: {
        user_id: params?.userId || undefined,
        ask_path: params?.askPath || undefined,
        limit: params?.limit ?? 100,
      },
    }
  )
  return data
}
