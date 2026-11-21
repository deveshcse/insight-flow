export type LlmCredentialPublic = {
  provider: string
  label: string
  configured: boolean
  server_configured: boolean
  key_last4: string | null
  has_base_url: boolean
  has_organization_id: boolean
  has_project_id: boolean
  has_workspace_id: boolean
  requires_base_url: boolean
  optional_fields: string[]
  default_models: string[]
}

export type LlmCredentialsListResponse = {
  providers: LlmCredentialPublic[]
}

export type LlmCredentialUpsertPayload = {
  api_key: string
  base_url?: string
  organization_id?: string
  project_id?: string
  workspace_id?: string
}

export type LlmCredentialValidateResponse = {
  ok: boolean
  detail: string
}
