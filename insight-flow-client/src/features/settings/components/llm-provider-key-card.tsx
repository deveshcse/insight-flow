"use client"

import { useState } from "react"
import { LoaderCircleIcon } from "lucide-react"

import { Button } from "@/components/ui/button"
import { LlmProviderKeyFields } from "@/features/settings/components/llm-provider-key-fields"
import { useLlmCredentialMutations } from "@/features/settings/hooks/use-llm-credentials"
import type { LlmCredentialPublic } from "@/features/settings/types"

type LlmProviderKeyCardProps = {
  credential: LlmCredentialPublic
}

export function LlmProviderKeyCard({ credential }: LlmProviderKeyCardProps) {
  const { upsert, remove, validate } = useLlmCredentialMutations()
  const [apiKey, setApiKey] = useState("")
  const [baseUrl, setBaseUrl] = useState("")
  const [organizationId, setOrganizationId] = useState("")
  const [projectId, setProjectId] = useState("")
  const [workspaceId, setWorkspaceId] = useState("")
  const [showAdvanced, setShowAdvanced] = useState(false)
  const [statusMessage, setStatusMessage] = useState<string | null>(null)

  const busy =
    upsert.isPending || remove.isPending || validate.isPending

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
    setStatusMessage(null)
    try {
      await upsert.mutateAsync({
        provider: credential.provider,
        payload: buildPayload(),
      })
      setApiKey("")
      setStatusMessage("Saved")
    } catch (error) {
      setStatusMessage(
        error instanceof Error ? error.message : "Could not save key"
      )
    }
  }

  async function onValidate() {
    setStatusMessage(null)
    try {
      const result = await validate.mutateAsync({
        provider: credential.provider,
        payload: apiKey.trim() ? buildPayload() : {},
      })
      setStatusMessage(result.ok ? "Key accepted" : result.detail || "Invalid")
    } catch (error) {
      setStatusMessage(
        error instanceof Error ? error.message : "Validation failed"
      )
    }
  }

  async function onRemove() {
    setStatusMessage(null)
    try {
      await remove.mutateAsync(credential.provider)
      setStatusMessage("Removed")
    } catch (error) {
      setStatusMessage(
        error instanceof Error ? error.message : "Could not remove key"
      )
    }
  }

  return (
    <section className="border-border space-y-3 border-b py-5 last:border-b-0">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h2 className="text-sm font-medium">{credential.label}</h2>
        {credential.configured ? (
          <p className="text-muted-foreground text-xs">
            Configured · ···{credential.key_last4}
          </p>
        ) : (
          <p className="text-muted-foreground text-xs">Not configured</p>
        )}
      </div>

      <LlmProviderKeyFields
        credential={credential}
        apiKey={apiKey}
        baseUrl={baseUrl}
        organizationId={organizationId}
        projectId={projectId}
        workspaceId={workspaceId}
        showAdvanced={showAdvanced}
        disabled={busy}
        onApiKeyChange={setApiKey}
        onBaseUrlChange={setBaseUrl}
        onOrganizationIdChange={setOrganizationId}
        onProjectIdChange={setProjectId}
        onWorkspaceIdChange={setWorkspaceId}
        onToggleAdvanced={() => setShowAdvanced((open) => !open)}
      />

      <div className="flex flex-wrap gap-2">
        <Button
          type="button"
          size="sm"
          onClick={() => void onSave()}
          disabled={busy || !apiKey.trim()}
        >
          {upsert.isPending ? (
            <LoaderCircleIcon className="animate-spin" />
          ) : null}
          Save
        </Button>
        <Button
          type="button"
          size="sm"
          variant="secondary"
          onClick={() => void onValidate()}
          disabled={busy || (!apiKey.trim() && !credential.configured)}
        >
          Validate
        </Button>
        {credential.configured ? (
          <Button
            type="button"
            size="sm"
            variant="outline"
            onClick={() => void onRemove()}
            disabled={busy}
          >
            Remove
          </Button>
        ) : null}
      </div>
      {statusMessage ? (
        <p className="text-muted-foreground text-xs">{statusMessage}</p>
      ) : null}
    </section>
  )
}
