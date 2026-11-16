import { create } from "zustand"

import type { User } from "@/features/auth/types"

type AuthState = {
  user: User | null
  accessToken: string | null
  setAuth: (user: User, accessToken: string) => void
  setAccessToken: (accessToken: string | null) => void
  setUser: (user: User | null) => void
  clearAuth: () => void
}

/** In-memory only — access token is never written to localStorage/sessionStorage. */
export const useAuthStore = create<AuthState>((set) => ({
  user: null,
  accessToken: null,
  setAuth: (user, accessToken) => set({ user, accessToken }),
  setAccessToken: (accessToken) => set({ accessToken }),
  setUser: (user) => set({ user }),
  clearAuth: () => set({ user: null, accessToken: null }),
}))
