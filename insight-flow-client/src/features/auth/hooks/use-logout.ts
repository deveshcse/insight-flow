"use client"

import { useMutation, useQueryClient } from "@tanstack/react-query"
import { useRouter } from "next/navigation"
import { toast } from "sonner"

import { logout } from "@/features/auth/api/auth"
import { authKeys } from "@/features/auth/api/query-keys"
import { useAuthStore } from "@/features/auth/store"

export function useLogout() {
  const router = useRouter()
  const queryClient = useQueryClient()
  const clearAuth = useAuthStore((state) => state.clearAuth)

  return useMutation({
    mutationKey: [...authKeys.all, "logout"],
    mutationFn: () => logout(),
    onSettled: () => {
      clearAuth()
      queryClient.removeQueries({ queryKey: authKeys.all })
      toast.success("Logged out")
      router.push("/login")
    },
  })
}
