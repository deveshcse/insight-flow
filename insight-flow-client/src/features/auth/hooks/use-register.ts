"use client"

import { useMutation, useQueryClient } from "@tanstack/react-query"
import { useRouter } from "next/navigation"
import { toast } from "sonner"

import { register } from "@/features/auth/api/auth"
import { authKeys } from "@/features/auth/api/query-keys"
import { useAuthStore } from "@/features/auth/store"
import type { RegisterPayload } from "@/features/auth/types"

export function useRegister() {
  const router = useRouter()
  const queryClient = useQueryClient()
  const setAuth = useAuthStore((state) => state.setAuth)

  return useMutation({
    mutationKey: [...authKeys.all, "register"],
    mutationFn: (payload: RegisterPayload) => register(payload),
    onSuccess: (data) => {
      setAuth(data.user, data.access_token)
      queryClient.setQueryData(authKeys.session(), data.user)
      toast.success("Account created")
      router.push("/dashboard")
    },
    onError: () => {
      toast.error("Could not create account")
    },
  })
}
