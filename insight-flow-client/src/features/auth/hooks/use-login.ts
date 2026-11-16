"use client"

import { useMutation } from "@tanstack/react-query"
import { useRouter } from "next/navigation"
import { toast } from "sonner"

import { login } from "@/features/auth/api/auth"
import { useAuthStore } from "@/features/auth/store"
import type { LoginPayload } from "@/features/auth/types"

export function useLogin() {
  const router = useRouter()
  const setAuth = useAuthStore((state) => state.setAuth)

  return useMutation({
    mutationFn: (payload: LoginPayload) => login(payload),
    onSuccess: (data) => {
      if (typeof window !== "undefined") {
        localStorage.setItem("refresh_token", data.refresh_token)
      }
      setAuth(data.user, data.access_token)
      toast.success("Logged in successfully")
      router.push("/dashboard")
    },
    onError: () => {
      toast.error("Invalid email or password")
    },
  })
}
