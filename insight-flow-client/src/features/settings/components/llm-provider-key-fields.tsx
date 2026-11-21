"use client"

import { useState } from "react"
import { EyeIcon, EyeOffIcon } from "lucide-react"

import { Button } from "@/components/ui/button"
import {
  InputGroup,
  InputGroupAddon,
  InputGroupButton,
  InputGroupInput,
} from "@/components/ui/input-group"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import type { LlmCredentialPublic } from "@/features/settings/types"
import { PROVIDER_META } from "@/features/settings/lib/provider-meta"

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
  const [showKey, setShowKey] = useState(false)
  const meta = PROVIDER_META[credential.provider]
  const hasOptional = credential.optional_fields.length > 0

  return (
    <div className="space-y-4">
      {meta ? (
        <p className="text-muted-foreground text-xs leading-relaxed">
          {meta.hint}{" "}
          <a
            href={meta.docsUrl}
            target="_blank"
            rel="noreferrer"
            className="text-foreground underline-offset-4 hover:underline"
          >
            {meta.docsLabel}
          </a>
        </p>
      ) : null}

      <div className="space-y-2">
        <Label htmlFor={`key-${credential.provider}`}>API key</Label>
        <InputGroup>
          <InputGroupInput
            id={`key-${credential.provider}`}
            type={showKey ? "text" : "password"}
            autoComplete="off"
            spellCheck={false}
            placeholder={
              credential.configured
                ? "Paste a new key to replace"
                : "Paste API key"
            }
            value={apiKey}
            onChange={(event) => onApiKeyChange(event.target.value)}
            disabled={disabled}
          />
          <InputGroupAddon align="inline-end">
            <InputGroupButton
              type="button"
              size="icon-xs"
              aria-label={showKey ? "Hide API key" : "Show API key"}
              onClick={() => setShowKey((open) => !open)}
            >
              {showKey ? <EyeOffIcon /> : <EyeIcon />}
            </InputGroupButton>
          </InputGroupAddon>
        </InputGroup>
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
          {credential.has_base_url && !baseUrl.trim() ? (
            <p className="text-muted-foreground text-xs">
              Leave blank to keep the saved endpoint when replacing the key.
            </p>
          ) : null}
        </div>
      ) : null}

      {hasOptional ? (
        <div className="space-y-2">
          <Button
            type="button"
            variant="ghost"
            size="sm"
            className="h-auto px-0 text-xs"
            onClick={onToggleAdvanced}
          >
            {showAdvanced ? "Hide optional fields" : "Optional fields"}
          </Button>
          {showAdvanced ? (
            <div className="grid gap-3 sm:grid-cols-2">
              {credential.optional_fields.includes("organization_id") ? (
                <div className="space-y-1.5">
                  <Label htmlFor={`org-${credential.provider}`}>
                    Organization ID
                  </Label>
                  <Input
                    id={`org-${credential.provider}`}
                    value={organizationId}
                    onChange={(event) =>
                      onOrganizationIdChange(event.target.value)
                    }
                    disabled={disabled}
                  />
                </div>
              ) : null}
              {credential.optional_fields.includes("project_id") ? (
                <div className="space-y-1.5">
                  <Label htmlFor={`proj-${credential.provider}`}>
                    Project ID
                  </Label>
                  <Input
                    id={`proj-${credential.provider}`}
                    value={projectId}
                    onChange={(event) => onProjectIdChange(event.target.value)}
                    disabled={disabled}
                  />
                </div>
              ) : null}
              {credential.optional_fields.includes("workspace_id") ? (
                <div className="space-y-1.5 sm:col-span-2">
                  <Label htmlFor={`ws-${credential.provider}`}>
                    Workspace ID
                  </Label>
                  <Input
                    id={`ws-${credential.provider}`}
                    value={workspaceId}
                    onChange={(event) =>
                      onWorkspaceIdChange(event.target.value)
                    }
                    disabled={disabled}
                  />
                </div>
              ) : null}
            </div>
          ) : null}
        </div>
      ) : null}
    </div>
  )
}
