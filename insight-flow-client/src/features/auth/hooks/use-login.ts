"use client"

import { useMutation, useQueryClient } from "@tanstack/react-query"
import { useRouter } from "next/navigation"
import { toast } from "sonner"

import { login } from "@/features/auth/api/auth"
import { authKeys } from "@/features/auth/api/query-keys"
import { useAuthStore } from "@/features/auth/store"
import type { LoginPayload } from "@/features/auth/types"

export function useLogin() {
  const router = useRouter()
  const queryClient = useQueryClient()
  const setAuth = useAuthStore((state) => state.setAuth)

  return useMutation({
    mutationKey: [...authKeys.all, "login"],
    mutationFn: (payload: LoginPayload) => login(payload),
    onSuccess: (data) => {
      setAuth(data.user, data.access_token)
      queryClient.setQueryData(authKeys.session(), data.user)
      toast.success("Logged in successfully")
      router.push("/dashboard")
    },
    onError: () => {
      toast.error("Invalid email or password")
    },
  })
}
