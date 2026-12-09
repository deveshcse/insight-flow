import { updatePreferences } from "@/features/auth/api/auth"
import { authKeys } from "@/features/auth/api/query-keys"
import { useAuthStore } from "@/features/auth/store"
import { getQueryClient } from "@/lib/query-client"

/** Keep Zustand + session query in sync before the preferences PATCH resolves. */
function syncTourCompletedLocally(completed: boolean) {
  const previousUser = useAuthStore.getState().user
  if (!previousUser) return
  const nextUser = { ...previousUser, product_tour_completed: completed }
  useAuthStore.getState().setUser(nextUser)
  getQueryClient().setQueryData(authKeys.session(), nextUser)
}

/** Persist tour completion on the user row (multi-device). */
export async function setProductTourCompleted(completed: boolean) {
  syncTourCompletedLocally(completed)
  try {
    const user = await updatePreferences({ product_tour_completed: completed })
    useAuthStore.getState().setUser(user)
    getQueryClient().setQueryData(authKeys.session(), user)
    return user
  } catch {
    // Keep optimistic local state so Skip/Done cannot reopen the tour.
    return useAuthStore.getState().user
  }
}
