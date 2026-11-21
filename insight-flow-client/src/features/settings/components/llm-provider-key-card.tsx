"use client"

import { useState } from "react"
import {
  CheckCircle2Icon,
  ChevronDownIcon,
  LoaderCircleIcon,
  ServerIcon,
} from "lucide-react"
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
import { useLlmProviderKeyForm } from "@/features/settings/hooks/use-llm-provider-key-form"
import type { LlmCredentialPublic } from "@/features/settings/types"

type LlmProviderKeyCardProps = {
  credential: LlmCredentialPublic
  defaultOpen?: boolean
}

export function LlmProviderKeyCard({
  credential,
  defaultOpen = false,
}: LlmProviderKeyCardProps) {
  const [open, setOpen] = useState(defaultOpen)
  const form = useLlmProviderKeyForm(credential, () => setOpen(false))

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
            apiKey={form.apiKey}
            baseUrl={form.baseUrl}
            organizationId={form.organizationId}
            projectId={form.projectId}
            workspaceId={form.workspaceId}
            showAdvanced={form.showAdvanced}
            disabled={form.busy}
            onApiKeyChange={form.setApiKey}
            onBaseUrlChange={form.setBaseUrl}
            onOrganizationIdChange={form.setOrganizationId}
            onProjectIdChange={form.setProjectId}
            onWorkspaceIdChange={form.setWorkspaceId}
            onToggleAdvanced={() => form.setShowAdvanced((value) => !value)}
          />

          <div className="flex flex-wrap gap-2">
            <Button
              type="button"
              size="sm"
              onClick={() => void form.onSave()}
              disabled={form.busy || !form.canSave}
            >
              {form.upsertPending ? (
                <LoaderCircleIcon className="animate-spin" />
              ) : null}
              {credential.configured ? "Replace key" : "Save key"}
            </Button>
            <Button
              type="button"
              size="sm"
              variant="secondary"
              onClick={() => void form.onValidate()}
              disabled={
                form.busy || (!form.apiKey.trim() && !credential.configured)
              }
            >
              {form.validatePending ? (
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
                onClick={() => form.setRemoveOpen(true)}
                disabled={form.busy}
              >
                Remove
              </Button>
            ) : null}
          </div>
        </CollapsibleContent>
      </Collapsible>

      <RemoveLlmKeyDialog
        open={form.removeOpen}
        providerLabel={credential.label}
        deleting={form.removePending}
        onOpenChange={form.setRemoveOpen}
        onConfirm={() => void form.onRemoveConfirm()}
      />
    </>
  )
}
