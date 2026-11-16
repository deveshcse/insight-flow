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

const DEFAULT_REDIRECT = "/app"

function useCredentialMutation<TPayload>({
  key,
  mutationFn,
  successMessage,
  errorMessage,
  redirectTo = DEFAULT_REDIRECT,
}: {
  key: string
  mutationFn: (payload: TPayload) => Promise<AuthResponse>
  successMessage: string
  errorMessage: string
  redirectTo?: string
}) {
  const setAuth = useAuthStore((state) => state.setAuth)
  const destination = redirectTo || DEFAULT_REDIRECT

  return useAppMutation<AuthResponse, Error, TPayload>(
    ({ router, queryClient }) => ({
      mutationKey: [...authKeys.all, key],
      mutationFn,
      onSuccess: (data) => {
        setAuth(data.user, data.access_token)
        queryClient.setQueryData(authKeys.session(), data.user)
        queryClient.setQueryData(authKeys.bootstrap(), data)
        toast.success(successMessage)
        router.replace(destination)
      },
      onError: () => {
        toast.error(errorMessage)
      },
    })
  )
}

export function useLogin(redirectTo = DEFAULT_REDIRECT) {
  return useCredentialMutation<LoginPayload>({
    key: "login",
    mutationFn: login,
    successMessage: "Logged in successfully",
    errorMessage: "Invalid email or password",
    redirectTo,
  })
}

export function useRegister(redirectTo = DEFAULT_REDIRECT) {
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
      router.replace("/login")
    },
  }))
}
