"use client"

import { toast } from "sonner"

import { login, logout, register } from "@/features/auth/api/auth"
import { authKeys } from "@/features/auth/api/query-keys"
import { useAuthStore } from "@/features/auth/store"
import type {
  AuthResponse,
  LoginPayload,
  RegisterPayload,
} from "@/features/auth/types"
import { useAppMutation } from "@/hooks/use-app-mutation"

function useCredentialMutation<TPayload>({
  key,
  mutationFn,
  successMessage,
  errorMessage,
  redirectTo,
}: {
  key: string
  mutationFn: (payload: TPayload) => Promise<AuthResponse>
  successMessage: string
  errorMessage: string
  redirectTo: string
}) {
  const setAuth = useAuthStore((state) => state.setAuth)

  return useAppMutation<AuthResponse, Error, TPayload>(
    ({ router, queryClient }) => ({
      mutationKey: [...authKeys.all, key],
      mutationFn,
      onSuccess: (data) => {
        setAuth(data.user, data.access_token)
        queryClient.setQueryData(authKeys.session(), data.user)
        void queryClient.invalidateQueries({ queryKey: authKeys.bootstrap() })
        toast.success(successMessage)
        router.push(redirectTo)
      },
      onError: () => {
        toast.error(errorMessage)
      },
    })
  )
}

export function useLogin(redirectTo: string) {
  return useCredentialMutation<LoginPayload>({
    key: "login",
    mutationFn: login,
    successMessage: "Logged in successfully",
    errorMessage: "Invalid email or password",
    redirectTo,
  })
}

export function useRegister(redirectTo: string) {
  return useCredentialMutation<RegisterPayload>({
    key: "register",
    mutationFn: register,
    successMessage: "Account created",
    errorMessage: "Could not create account",
    redirectTo,
  })
}

export function useLogout() {
  const clearAuth = useAuthStore((state) => state.clearAuth)

  return useAppMutation(({ router, queryClient }) => ({
    mutationKey: [...authKeys.all, "logout"],
    mutationFn: logout,
    onSettled: () => {
      clearAuth()
      queryClient.removeQueries({ queryKey: authKeys.all })
      toast.success("Logged out")
      router.push("/login")
    },
  }))
}
