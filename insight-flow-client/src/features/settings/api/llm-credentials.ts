import { apiClient } from "@/lib/api-client"

import type {
  LlmCredentialPublic,
  LlmCredentialsListResponse,
  LlmCredentialUpsertPayload,
  LlmCredentialValidateResponse,
} from "@/features/settings/types"

export async function listLlmCredentials(): Promise<LlmCredentialsListResponse> {
  const { data } = await apiClient.get<LlmCredentialsListResponse>(
    "/settings/llm-credentials"
  )
  return data
}

export async function upsertLlmCredential(
  provider: string,
  payload: LlmCredentialUpsertPayload
): Promise<LlmCredentialPublic> {
  const { data } = await apiClient.put<LlmCredentialPublic>(
    `/settings/llm-credentials/${provider}`,
    payload
  )
  return data
}

export async function deleteLlmCredential(provider: string): Promise<void> {
  await apiClient.delete(`/settings/llm-credentials/${provider}`)
}

export async function validateLlmCredential(
  provider: string,
  payload: Partial<LlmCredentialUpsertPayload> = {}
): Promise<LlmCredentialValidateResponse> {
  const { data } = await apiClient.post<LlmCredentialValidateResponse>(
    `/settings/llm-credentials/${provider}/validate`,
    payload
  )
  return data
}
