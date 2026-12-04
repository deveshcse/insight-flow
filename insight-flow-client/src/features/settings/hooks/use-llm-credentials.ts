"use client"

import { useAppMutation } from "@/hooks/use-app-mutation"
import { useAuthenticatedQuery } from "@/hooks/use-authenticated-query"
import { analysisKeys } from "@/features/analysis/api/query-keys"
import {
  deleteLlmCredential,
  listLlmCredentials,
  upsertLlmCredential,
  validateLlmCredential,
} from "@/features/settings/api/llm-credentials"
import { settingsKeys } from "@/features/settings/api/query-keys"
import type {
  LlmCredentialUpsertPayload,
  LlmCredentialsListResponse,
} from "@/features/settings/types"

export function useLlmCredentialsList() {
  return useAuthenticatedQuery<LlmCredentialsListResponse>(() => ({
    queryKey: settingsKeys.llmCredentials(),
    queryFn: listLlmCredentials,
    staleTime: 30_000,
  }))
}

export function useLlmCredentialMutations() {
  const upsert = useAppMutation(({ queryClient }) => ({
    mutationFn: ({
      provider,
      payload,
    }: {
      provider: string
      payload: LlmCredentialUpsertPayload
    }) => upsertLlmCredential(provider, payload),
    onSuccess: async () => {
      await queryClient.invalidateQueries({
        queryKey: settingsKeys.llmCredentials(),
      })
      await queryClient.invalidateQueries({
        queryKey: analysisKeys.llmOptions(),
      })
    },
  }))

  const remove = useAppMutation(({ queryClient }) => ({
    mutationFn: (provider: string) => deleteLlmCredential(provider),
    onSuccess: async () => {
      await queryClient.invalidateQueries({
        queryKey: settingsKeys.llmCredentials(),
      })
      await queryClient.invalidateQueries({
        queryKey: analysisKeys.llmOptions(),
      })
    },
  }))

  const validate = useAppMutation(() => ({
    mutationFn: ({
      provider,
      payload,
    }: {
      provider: string
      payload: Partial<LlmCredentialUpsertPayload>
    }) => validateLlmCredential(provider, payload),
  }))

  return { upsert, remove, validate }
}
