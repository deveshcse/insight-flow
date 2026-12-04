"use client"

import {
  useQuery,
  useQueryClient,
  type DefaultError,
  type QueryClient,
  type UseQueryOptions,
  type UseQueryResult,
} from "@tanstack/react-query"

import { useAuthStore } from "@/features/auth/store"

type QueryHelpers = {
  queryClient: QueryClient
}

/**
 * Like `useAppQuery`, but waits for the in-memory access token before firing
 * and keeps `isLoading` true while waiting so components show scoped loaders
 * instead of flashing empty/error states or firing 401s on page refresh.
 */
export function useAuthenticatedQuery<
  TQueryFnData = unknown,
  TError = DefaultError,
  TData = TQueryFnData,
  TQueryKey extends readonly unknown[] = readonly unknown[],
>(
  options: (
    helpers: QueryHelpers
  ) => UseQueryOptions<TQueryFnData, TError, TData, TQueryKey>
): UseQueryResult<TData, TError> {
  const queryClient = useQueryClient()
  const hasAccessToken = useAuthStore((state) => Boolean(state.accessToken))
  const resolved = options({ queryClient })
  const callerEnabled = resolved.enabled ?? true
  const isWaitingForAuth = callerEnabled !== false && !hasAccessToken

  const enabledOption =
    typeof callerEnabled === "function"
      ? (query: Parameters<typeof callerEnabled>[0]) =>
          hasAccessToken && callerEnabled(query)
      : Boolean(callerEnabled) && hasAccessToken

  const query = useQuery({
    ...resolved,
    enabled: enabledOption,
  })

  if (!isWaitingForAuth || query.data !== undefined) {
    return query
  }

  return {
    ...query,
    isLoading: true,
  } as UseQueryResult<TData, TError>
}
