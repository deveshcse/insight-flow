"use client"

import { updatePreferences } from "@/features/auth/api/auth"
import { authKeys } from "@/features/auth/api/query-keys"
import { useAuthStore } from "@/features/auth/store"
import type { User, UserPreferencesUpdate } from "@/features/auth/types"
import { useAppMutation } from "@/hooks/use-app-mutation"

/** PATCH /auth/preferences and keep session + Zustand user in sync. */
export function useUpdatePreferences() {
  const setUser = useAuthStore((state) => state.setUser)

  return useAppMutation<User, Error, UserPreferencesUpdate>(
    ({ queryClient }) => ({
      mutationKey: [...authKeys.all, "preferences"],
      mutationFn: updatePreferences,
      onSuccess: (user) => {
        setUser(user)
        queryClient.setQueryData(authKeys.session(), user)
      },
    })
  )
}
