"use client"

import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import type { LlmCredentialPublic } from "@/features/settings/types"

type LlmProviderKeyFieldsProps = {
  credential: LlmCredentialPublic
  apiKey: string
  baseUrl: string
  organizationId: string
  projectId: string
  workspaceId: string
  showAdvanced: boolean
  disabled?: boolean
  onApiKeyChange: (value: string) => void
  onBaseUrlChange: (value: string) => void
  onOrganizationIdChange: (value: string) => void
  onProjectIdChange: (value: string) => void
  onWorkspaceIdChange: (value: string) => void
  onToggleAdvanced: () => void
}

export function LlmProviderKeyFields({
  credential,
  apiKey,
  baseUrl,
  organizationId,
  projectId,
  workspaceId,
  showAdvanced,
  disabled = false,
  onApiKeyChange,
  onBaseUrlChange,
  onOrganizationIdChange,
  onProjectIdChange,
  onWorkspaceIdChange,
  onToggleAdvanced,
}: LlmProviderKeyFieldsProps) {
  const hasOptional = credential.optional_fields.length > 0

  return (
    <>
      <div className="space-y-2">
        <Label htmlFor={`key-${credential.provider}`}>API key</Label>
        <Input
          id={`key-${credential.provider}`}
          type="password"
          autoComplete="off"
          placeholder={
            credential.configured
              ? "Paste a new key to replace"
              : "Paste API key"
          }
          value={apiKey}
          onChange={(event) => onApiKeyChange(event.target.value)}
          disabled={disabled}
        />
      </div>

      {credential.requires_base_url ? (
        <div className="space-y-2">
          <Label htmlFor={`base-${credential.provider}`}>Endpoint URL</Label>
          <Input
            id={`base-${credential.provider}`}
            type="url"
            placeholder="https://YOUR-RESOURCE.openai.azure.com"
            value={baseUrl}
            onChange={(event) => onBaseUrlChange(event.target.value)}
            disabled={disabled}
          />
        </div>
      ) : null}

      {hasOptional ? (
        <div className="space-y-2">
          <Button
            type="button"
            variant="ghost"
            size="sm"
            className="px-0"
            onClick={onToggleAdvanced}
          >
            {showAdvanced ? "Hide advanced" : "Advanced (optional)"}
          </Button>
          {showAdvanced ? (
            <div className="grid gap-2 sm:grid-cols-2">
              {credential.optional_fields.includes("organization_id") ? (
                <Input
                  placeholder="Organization ID"
                  value={organizationId}
                  onChange={(event) =>
                    onOrganizationIdChange(event.target.value)
                  }
                  disabled={disabled}
                />
              ) : null}
              {credential.optional_fields.includes("project_id") ? (
                <Input
                  placeholder="Project ID"
                  value={projectId}
                  onChange={(event) => onProjectIdChange(event.target.value)}
                  disabled={disabled}
                />
              ) : null}
              {credential.optional_fields.includes("workspace_id") ? (
                <Input
                  placeholder="Workspace ID"
                  value={workspaceId}
                  onChange={(event) =>
                    onWorkspaceIdChange(event.target.value)
                  }
                  disabled={disabled}
                />
              ) : null}
            </div>
          ) : null}
        </div>
      ) : null}
    </>
  )
}
