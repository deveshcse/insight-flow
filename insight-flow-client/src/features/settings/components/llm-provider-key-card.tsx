"use client"

import { useState } from "react"
import {
  CheckCircle2Icon,
  ChevronDownIcon,
  LoaderCircleIcon,
  ServerIcon,
} from "lucide-react"
import { toast } from "sonner"
import { cn } from "cn"

import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import {
  Collapsible,
  CollapsibleContent,
  CollapsibleTrigger,
} from "@/components/ui/collapsible"
import { LlmProviderKeyFields } from "@/features/settings/components/llm-provider-key-fields"
import { RemoveLlmKeyDialog } from "@/features/settings/components/remove-llm-key-dialog"
import { useLlmCredentialMutations } from "@/features/settings/hooks/use-llm-credentials"
import { apiErrorMessage } from "@/features/settings/lib/api-error-message"
import type { LlmCredentialPublic } from "@/features/settings/types"

type LlmProviderKeyCardProps = {
  credential: LlmCredentialPublic
  defaultOpen?: boolean
}

export function LlmProviderKeyCard({
  credential,
  defaultOpen = false,
}: LlmProviderKeyCardProps) {
  const { upsert, remove, validate } = useLlmCredentialMutations()
  const [open, setOpen] = useState(defaultOpen)
  const [removeOpen, setRemoveOpen] = useState(false)
  const [apiKey, setApiKey] = useState("")
  const [baseUrl, setBaseUrl] = useState("")
  const [organizationId, setOrganizationId] = useState("")
  const [projectId, setProjectId] = useState("")
  const [workspaceId, setWorkspaceId] = useState("")
  const [showAdvanced, setShowAdvanced] = useState(false)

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
      setOpen(false)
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
      setOpen(false)
    } catch (error) {
      toast.error(apiErrorMessage(error, "Could not remove key"))
    }
  }

  return (
    <>
      <Collapsible
        open={open}
        onOpenChange={setOpen}
        className="border-border rounded-xl border"
      >
        <CollapsibleTrigger asChild>
          <button
            type="button"
            className="hover:bg-muted/40 flex w-full items-center gap-3 px-4 py-3 text-left transition-colors"
          >
            <div className="min-w-0 flex-1 space-y-1">
              <div className="flex flex-wrap items-center gap-2">
                <span className="text-sm font-medium">{credential.label}</span>
                {credential.configured ? (
                  <Badge variant="secondary" className="gap-1">
                    <CheckCircle2Icon />
                    Your key ···{credential.key_last4}
                  </Badge>
                ) : credential.server_configured ? (
                  <Badge variant="outline" className="gap-1">
                    <ServerIcon />
                    Server default
                  </Badge>
                ) : (
                  <Badge variant="outline">Not set</Badge>
                )}
              </div>
              {!open &&
              credential.server_configured &&
              !credential.configured &&
              credential.default_models.length ? (
                <p className="text-muted-foreground truncate text-xs">
                  {credential.default_models.slice(0, 2).join(" · ")}
                </p>
              ) : null}
            </div>
            <ChevronDownIcon
              className={cn(
                "text-muted-foreground size-4 shrink-0 transition-transform",
                open && "rotate-180"
              )}
            />
          </button>
        </CollapsibleTrigger>

        <CollapsibleContent className="border-border space-y-4 border-t px-4 py-4">
          {credential.server_configured && !credential.configured ? (
            <p className="text-muted-foreground text-xs leading-relaxed">
              Works from the server env without your key. Saving a key here
              overrides that default for your account.
              {credential.default_models.length
                ? ` Models: ${credential.default_models.join(" · ")}.`
                : null}
            </p>
          ) : null}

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
            onToggleAdvanced={() => setShowAdvanced((value) => !value)}
          />

          <div className="flex flex-wrap gap-2">
            <Button
              type="button"
              size="sm"
              onClick={() => void onSave()}
              disabled={busy || !canSave}
            >
              {upsert.isPending ? (
                <LoaderCircleIcon className="animate-spin" />
              ) : null}
              {credential.configured ? "Replace key" : "Save key"}
            </Button>
            <Button
              type="button"
              size="sm"
              variant="secondary"
              onClick={() => void onValidate()}
              disabled={busy || (!apiKey.trim() && !credential.configured)}
            >
              {validate.isPending ? (
                <LoaderCircleIcon className="animate-spin" />
              ) : null}
              Test connection
            </Button>
            {credential.configured ? (
              <Button
                type="button"
                size="sm"
                variant="ghost"
                className="text-destructive hover:text-destructive"
                onClick={() => setRemoveOpen(true)}
                disabled={busy}
              >
                Remove
              </Button>
            ) : null}
          </div>
        </CollapsibleContent>
      </Collapsible>

      <RemoveLlmKeyDialog
        open={removeOpen}
        providerLabel={credential.label}
        deleting={remove.isPending}
        onOpenChange={setRemoveOpen}
        onConfirm={() => void onRemoveConfirm()}
      />
    </>
  )
}
