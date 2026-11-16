"use client"

import {
  useMutation,
  useQueryClient,
  type DefaultError,
  type QueryClient,
  type UseMutationOptions,
} from "@tanstack/react-query"
import { useRouter } from "next/navigation"

type MutationHelpers = {
  router: ReturnType<typeof useRouter>
  queryClient: QueryClient
}

export function useAppMutation<
  TData = unknown,
  TError = DefaultError,
  TVariables = void,
  TContext = unknown,
>(
  options: (
    helpers: MutationHelpers
  ) => UseMutationOptions<TData, TError, TVariables, TContext>
) {
  const router = useRouter()
  const queryClient = useQueryClient()

  return useMutation(options({ router, queryClient }))
}
