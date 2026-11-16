"use client"

import { getSession } from "@/features/auth/api/auth"
import { authKeys } from "@/features/auth/api/query-keys"
import { useAuthStore } from "@/features/auth/store"
import { useAppQuery } from "@/hooks/use-app-query"

export function useSession() {
  const accessToken = useAuthStore((state) => state.accessToken)
  const setUser = useAuthStore((state) => state.setUser)

  return useAppQuery(() => ({
    queryKey: authKeys.session(),
    queryFn: async () => {
      const user = await getSession()
      setUser(user)
      return user
    },
    enabled: Boolean(accessToken),
    retry: false,
    staleTime: 60 * 1000,
  }))
}
