"use client"

import { useState } from "react"
import type { UseFormReturn } from "react-hook-form"
import { EyeIcon, EyeOffIcon } from "lucide-react"

import { Button } from "@/components/ui/button"
import { Field, FieldError, FieldLabel } from "@/components/ui/field"
import {
  InputGroup,
  InputGroupAddon,
  InputGroupButton,
  InputGroupInput,
} from "@/components/ui/input-group"
import { Input } from "@/components/ui/input"
import type { LlmKeyFormInput } from "@/features/settings/schemas"
import type { LlmCredentialPublic } from "@/features/settings/types"
import { PROVIDER_META } from "@/features/settings/lib/provider-meta"

type LlmProviderKeyFieldsProps = {
  credential: LlmCredentialPublic
  form: UseFormReturn<LlmKeyFormInput>
  showAdvanced: boolean
  disabled?: boolean
  onToggleAdvanced: () => void
}

export function LlmProviderKeyFields({
  credential,
  form,
  showAdvanced,
  disabled = false,
  onToggleAdvanced,
}: LlmProviderKeyFieldsProps) {
  const [showKey, setShowKey] = useState(false)
  const meta = PROVIDER_META[credential.provider]
  const hasOptional = credential.optional_fields.length > 0
  const errors = form.formState.errors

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

      <Field data-invalid={Boolean(errors.api_key)}>
        <FieldLabel htmlFor={`key-${credential.provider}`}>API key</FieldLabel>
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
            disabled={disabled}
            aria-invalid={Boolean(errors.api_key)}
            {...form.register("api_key")}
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
        <FieldError errors={[errors.api_key]} />
      </Field>

      {credential.requires_base_url ? (
        <Field data-invalid={Boolean(errors.base_url)}>
          <FieldLabel htmlFor={`base-${credential.provider}`}>
            Endpoint URL
          </FieldLabel>
          <Input
            id={`base-${credential.provider}`}
            type="url"
            placeholder="https://YOUR-RESOURCE.openai.azure.com"
            disabled={disabled}
            aria-invalid={Boolean(errors.base_url)}
            {...form.register("base_url")}
          />
          {credential.has_base_url ? (
            <p className="text-muted-foreground text-xs">
              Leave blank to keep the saved endpoint when replacing the key.
            </p>
          ) : null}
          <FieldError errors={[errors.base_url]} />
        </Field>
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
                <Field>
                  <FieldLabel htmlFor={`org-${credential.provider}`}>
                    Organization ID
                  </FieldLabel>
                  <Input
                    id={`org-${credential.provider}`}
                    disabled={disabled}
                    {...form.register("organization_id")}
                  />
                </Field>
              ) : null}
              {credential.optional_fields.includes("project_id") ? (
                <Field>
                  <FieldLabel htmlFor={`proj-${credential.provider}`}>
                    Project ID
                  </FieldLabel>
                  <Input
                    id={`proj-${credential.provider}`}
                    disabled={disabled}
                    {...form.register("project_id")}
                  />
                </Field>
              ) : null}
              {credential.optional_fields.includes("workspace_id") ? (
                <Field className="sm:col-span-2">
                  <FieldLabel htmlFor={`ws-${credential.provider}`}>
                    Workspace ID
                  </FieldLabel>
                  <Input
                    id={`ws-${credential.provider}`}
                    disabled={disabled}
                    {...form.register("workspace_id")}
                  />
                </Field>
              ) : null}
            </div>
          ) : null}
        </div>
      ) : null}
    </div>
  )
}
