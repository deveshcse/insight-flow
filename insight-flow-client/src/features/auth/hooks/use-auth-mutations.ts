"use client"

import { toast } from "sonner"

import {
  forgotPassword,
  login,
  logout,
  register,
  resetPassword,
} from "@/features/auth/api/auth"
import { authKeys } from "@/features/auth/api/query-keys"
import { useAuthStore } from "@/features/auth/store"
import type {
  AuthResponse,
  ForgotPasswordPayload,
  LoginPayload,
  MessageResponse,
  RegisterPayload,
  ResetPasswordPayload,
} from "@/features/auth/types"
import { useAppMutation } from "@/hooks/use-app-mutation"
import { apiErrorMessage } from "@/lib/api-error-message"

const DEFAULT_REDIRECT = "/app"

function useCredentialMutation<TPayload>({
  key,
  mutationFn,
  successMessage,
  errorFallback,
  redirectTo = DEFAULT_REDIRECT,
}: {
  key: string
  mutationFn: (payload: TPayload) => Promise<AuthResponse>
  successMessage: string
  errorFallback: string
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
      onError: (error) => {
        toast.error(apiErrorMessage(error, errorFallback))
      },
    })
  )
}

export function useLogin(redirectTo = DEFAULT_REDIRECT) {
  return useCredentialMutation<LoginPayload>({
    key: "login",
    mutationFn: login,
    successMessage: "Logged in successfully",
    errorFallback: "Invalid email or password",
    redirectTo,
  })
}

export function useRegister(redirectTo = DEFAULT_REDIRECT) {
  return useCredentialMutation<RegisterPayload>({
    key: "register",
    mutationFn: register,
    successMessage: "Account created",
    errorFallback: "Could not create account",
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

export function useForgotPassword() {
  return useAppMutation<MessageResponse, Error, ForgotPasswordPayload>(() => ({
    mutationKey: [...authKeys.all, "forgot-password"],
    mutationFn: forgotPassword,
    onSuccess: (data) => {
      toast.success(data.message)
    },
    onError: (error) => {
      toast.error(
        apiErrorMessage(error, "No account found with this email.")
      )
    },
  }))
}

export function useResetPassword() {
  return useAppMutation<MessageResponse, Error, ResetPasswordPayload>(
    ({ router }) => ({
      mutationKey: [...authKeys.all, "reset-password"],
      mutationFn: resetPassword,
      onSuccess: (data) => {
        toast.success(data.message)
        router.replace("/login")
      },
      onError: (error) => {
        toast.error(
          apiErrorMessage(
            error,
            "Could not reset password. The link may be invalid or expired."
          )
        )
      },
    })
  )
}
