"use client"

import { useMemo, useState } from "react"
import { useForm } from "react-hook-form"
import { zodResolver } from "@hookform/resolvers/zod"
import { toast } from "sonner"

import { useLlmCredentialMutations } from "@/features/settings/hooks/use-llm-credentials"
import { apiErrorMessage } from "@/features/settings/lib/api-error-message"
import {
  buildLlmKeySchema,
  type LlmKeyFormInput,
} from "@/features/settings/schemas"
import type { LlmCredentialPublic } from "@/features/settings/types"

const EMPTY: LlmKeyFormInput = {
  api_key: "",
  base_url: "",
  organization_id: "",
  project_id: "",
  workspace_id: "",
}

export function useLlmProviderKeyForm(
  credential: LlmCredentialPublic,
  onSaved?: () => void
) {
  const { upsert, remove, validate } = useLlmCredentialMutations()
  const [showAdvanced, setShowAdvanced] = useState(false)
  const [removeOpen, setRemoveOpen] = useState(false)

  const schema = useMemo(
    () =>
      buildLlmKeySchema(
        credential.requires_base_url && !credential.has_base_url
      ),
    [credential.requires_base_url, credential.has_base_url]
  )

  const form = useForm<LlmKeyFormInput>({
    resolver: zodResolver(schema),
    defaultValues: EMPTY,
  })

  const busy = upsert.isPending || remove.isPending || validate.isPending
  const apiKey = form.watch("api_key")

  function buildPayload(values: LlmKeyFormInput) {
    return {
      api_key: values.api_key.trim(),
      ...(values.base_url.trim() ? { base_url: values.base_url.trim() } : {}),
      ...(values.organization_id.trim()
        ? { organization_id: values.organization_id.trim() }
        : {}),
      ...(values.project_id.trim()
        ? { project_id: values.project_id.trim() }
        : {}),
      ...(values.workspace_id.trim()
        ? { workspace_id: values.workspace_id.trim() }
        : {}),
    }
  }

  const onSave = form.handleSubmit(async (values) => {
    try {
      await upsert.mutateAsync({
        provider: credential.provider,
        payload: buildPayload(values),
      })
      form.reset(EMPTY)
      toast.success(`${credential.label} key saved`)
      onSaved?.()
    } catch (error) {
      toast.error(apiErrorMessage(error, "Could not save key"))
    }
  })

  async function onValidate() {
    const values = form.getValues()
    if (!values.api_key.trim() && !credential.configured) {
      form.setError("api_key", { message: "API key is required to test" })
      return
    }
    try {
      const result = await validate.mutateAsync({
        provider: credential.provider,
        payload: values.api_key.trim() ? buildPayload(values) : {},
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
    form,
    showAdvanced,
    setShowAdvanced,
    removeOpen,
    setRemoveOpen,
    busy,
    canSave: Boolean(apiKey.trim()),
    upsertPending: upsert.isPending,
    validatePending: validate.isPending,
    removePending: remove.isPending,
    onSave,
    onValidate,
    onRemoveConfirm,
  }
}
