"use client"

import { useState } from "react"
import { toast } from "sonner"

import { useLlmCredentialMutations } from "@/features/settings/hooks/use-llm-credentials"
import { apiErrorMessage } from "@/features/settings/lib/api-error-message"
import type { LlmCredentialPublic } from "@/features/settings/types"

export function useLlmProviderKeyForm(
  credential: LlmCredentialPublic,
  onSaved?: () => void
) {
  const { upsert, remove, validate } = useLlmCredentialMutations()
  const [apiKey, setApiKey] = useState("")
  const [baseUrl, setBaseUrl] = useState("")
  const [organizationId, setOrganizationId] = useState("")
  const [projectId, setProjectId] = useState("")
  const [workspaceId, setWorkspaceId] = useState("")
  const [showAdvanced, setShowAdvanced] = useState(false)
  const [removeOpen, setRemoveOpen] = useState(false)

  const busy = upsert.isPending || remove.isPending || validate.isPending
  const canSave =
    Boolean(apiKey.trim()) &&
    (!credential.requires_base_url ||
      Boolean(baseUrl.trim()) ||
      credential.has_base_url)

  function buildPayload() {
    return {
      api_key: apiKey.trim(),
      ...(baseUrl.trim() ? { base_url: baseUrl.trim() } : {}),
      ...(organizationId.trim()
        ? { organization_id: organizationId.trim() }
        : {}),
      ...(projectId.trim() ? { project_id: projectId.trim() } : {}),
      ...(workspaceId.trim() ? { workspace_id: workspaceId.trim() } : {}),
    }
  }

  async function onSave() {
    try {
      await upsert.mutateAsync({
        provider: credential.provider,
        payload: buildPayload(),
      })
      setApiKey("")
      setBaseUrl("")
      toast.success(`${credential.label} key saved`)
      onSaved?.()
    } catch (error) {
      toast.error(apiErrorMessage(error, "Could not save key"))
    }
  }

  async function onValidate() {
    try {
      const result = await validate.mutateAsync({
        provider: credential.provider,
        payload: apiKey.trim() ? buildPayload() : {},
      })
      if (result.ok) toast.success(`${credential.label} key accepted`)
      else toast.error(result.detail || "Key was rejected")
    } catch (error) {
      toast.error(apiErrorMessage(error, "Validation failed"))
    }
  }

  async function onRemoveConfirm() {
    try {
      await remove.mutateAsync(credential.provider)
      setRemoveOpen(false)
      toast.success(`${credential.label} key removed`)
      onSaved?.()
    } catch (error) {
      toast.error(apiErrorMessage(error, "Could not remove key"))
    }
  }

  return {
    apiKey,
    setApiKey,
    baseUrl,
    setBaseUrl,
    organizationId,
    setOrganizationId,
    projectId,
    setProjectId,
    workspaceId,
    setWorkspaceId,
    showAdvanced,
    setShowAdvanced,
    removeOpen,
    setRemoveOpen,
    busy,
    canSave,
    upsertPending: upsert.isPending,
    validatePending: validate.isPending,
    removePending: remove.isPending,
    onSave,
    onValidate,
    onRemoveConfirm,
  }
}
