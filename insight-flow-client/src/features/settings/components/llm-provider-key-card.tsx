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

function ServerDefaultRow({ credential }: { credential: LlmCredentialPublic }) {
  return (
    <div className="border-border flex items-center gap-3 rounded-xl border px-4 py-3">
      <div className="min-w-0 flex-1 space-y-1">
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-sm font-medium">{credential.label}</span>
          <Badge variant="outline" className="gap-1">
            <ServerIcon />
            Server default
          </Badge>
        </div>
        {credential.default_models.length ? (
          <p className="text-muted-foreground truncate text-xs">
            {credential.default_models.slice(0, 2).join(" · ")}
          </p>
        ) : (
          <p className="text-muted-foreground text-xs">
            Available from the server — no key needed.
          </p>
        )}
      </div>
    </div>
  )
}

export function LlmProviderKeyCard({
  credential,
  defaultOpen = false,
}: LlmProviderKeyCardProps) {
  const isServerDefaultOnly =
    credential.server_configured && !credential.configured

  const [open, setOpen] = useState(defaultOpen)
  const form = useLlmProviderKeyForm(credential, () => setOpen(false))

  if (isServerDefaultOnly) {
    return <ServerDefaultRow credential={credential} />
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
            <div className="min-w-0 flex-1">
              <div className="flex flex-wrap items-center gap-2">
                <span className="text-sm font-medium">{credential.label}</span>
                {credential.configured ? (
                  <Badge variant="secondary" className="gap-1">
                    <CheckCircle2Icon />
                    Your key ···{credential.key_last4}
                  </Badge>
                ) : (
                  <Badge variant="outline">Not set</Badge>
                )}
              </div>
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
