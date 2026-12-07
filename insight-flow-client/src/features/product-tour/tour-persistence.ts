import { updatePreferences } from "@/features/auth/api/auth"
import { useAuthStore } from "@/features/auth/store"

/** Persist tour completion on the user row (multi-device). */
export async function setProductTourCompleted(completed: boolean) {
  const user = await updatePreferences({ product_tour_completed: completed })
  useAuthStore.getState().setUser(user)
  return user
}
