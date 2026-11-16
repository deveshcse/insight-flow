"use client"

import { useMutation } from "@tanstack/react-query"
import { useRouter } from "next/navigation"
import { toast } from "sonner"

import { register } from "@/features/auth/api/auth"
import { useAuthStore } from "@/features/auth/store"
import type { RegisterPayload } from "@/features/auth/types"

export function useRegister() {
  const router = useRouter()
  const setAuth = useAuthStore((state) => state.setAuth)

  return useMutation({
    mutationFn: (payload: RegisterPayload) => register(payload),
    onSuccess: (data) => {
      if (typeof window !== "undefined") {
        localStorage.setItem("refresh_token", data.refresh_token)
      }
      setAuth(data.user, data.access_token)
      toast.success("Account created")
      router.push("/dashboard")
    },
    onError: () => {
      toast.error("Could not create account")
    },
  })
}
