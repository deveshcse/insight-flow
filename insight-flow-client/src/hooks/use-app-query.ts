"use client"

import {
  useQuery,
  useQueryClient,
  type DefaultError,
  type QueryClient,
  type UseQueryOptions,
} from "@tanstack/react-query"

type QueryHelpers = {
  queryClient: QueryClient
}

export function useAppQuery<
  TQueryFnData = unknown,
  TError = DefaultError,
  TData = TQueryFnData,
  TQueryKey extends readonly unknown[] = readonly unknown[],
>(
  options: (
    helpers: QueryHelpers
  ) => UseQueryOptions<TQueryFnData, TError, TData, TQueryKey>
) {
  const queryClient = useQueryClient()

  return useQuery(options({ queryClient }))
}
