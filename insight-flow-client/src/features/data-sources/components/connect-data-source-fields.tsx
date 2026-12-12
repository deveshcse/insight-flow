"use client"

import type { UseFormReturn } from "react-hook-form"

import { Field, FieldError, FieldGroup, FieldLabel } from "@/components/ui/field"
import { Input } from "@/components/ui/input"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import {
  SSL_MODES,
  type ConnectDataSourceInput,
  type SslMode,
} from "@/features/data-sources/schemas"

type ConnectDataSourceFieldsProps = {
  form: UseFormReturn<ConnectDataSourceInput>
}

export function ConnectDataSourceFields({ form }: ConnectDataSourceFieldsProps) {
  const { errors } = form.formState
  const sslMode = form.watch("ssl_mode")

  return (
    <FieldGroup className="grid gap-3 p-2 sm:grid-cols-2">
      <Field className="sm:col-span-2" data-invalid={Boolean(errors.name)}>
        <FieldLabel htmlFor="connect-name">Name</FieldLabel>
        <Input
          id="connect-name"
          type="text"
          aria-invalid={Boolean(errors.name)}
          {...form.register("name")}
        />
        <FieldError errors={[errors.name]} />
      </Field>

      <Field data-invalid={Boolean(errors.host)}>
        <FieldLabel htmlFor="connect-host">Host</FieldLabel>
        <Input
          id="connect-host"
          type="text"
          aria-invalid={Boolean(errors.host)}
          {...form.register("host")}
        />
        <FieldError errors={[errors.host]} />
      </Field>

      <Field data-invalid={Boolean(errors.port)}>
        <FieldLabel htmlFor="connect-port">Port</FieldLabel>
        <Input
          id="connect-port"
          type="text"
          inputMode="numeric"
          aria-invalid={Boolean(errors.port)}
          {...form.register("port", { valueAsNumber: true })}
        />
        <FieldError errors={[errors.port]} />
      </Field>

      <Field data-invalid={Boolean(errors.database_name)}>
        <FieldLabel htmlFor="connect-database_name">Database</FieldLabel>
        <Input
          id="connect-database_name"
          type="text"
          aria-invalid={Boolean(errors.database_name)}
          {...form.register("database_name")}
        />
        <FieldError errors={[errors.database_name]} />
      </Field>

      <Field data-invalid={Boolean(errors.username)}>
        <FieldLabel htmlFor="connect-username">Username</FieldLabel>
        <Input
          id="connect-username"
          type="text"
          aria-invalid={Boolean(errors.username)}
          {...form.register("username")}
        />
        <FieldError errors={[errors.username]} />
      </Field>

      <Field data-invalid={Boolean(errors.password)}>
        <FieldLabel htmlFor="connect-password">Password</FieldLabel>
        <Input
          id="connect-password"
          type="password"
          aria-invalid={Boolean(errors.password)}
          {...form.register("password")}
        />
        <FieldError errors={[errors.password]} />
      </Field>

      <Field data-invalid={Boolean(errors.ssl_mode)}>
        <FieldLabel htmlFor="connect-ssl_mode">SSL mode</FieldLabel>
        <Select
          value={sslMode}
          onValueChange={(value) =>
            form.setValue("ssl_mode", value as SslMode, {
              shouldValidate: true,
              shouldDirty: true,
            })
          }
        >
          <SelectTrigger
            id="connect-ssl_mode"
            className="w-full"
            aria-invalid={Boolean(errors.ssl_mode)}
          >
            <SelectValue placeholder="Choose SSL mode" />
          </SelectTrigger>
          <SelectContent>
            {SSL_MODES.map((mode) => (
              <SelectItem key={mode} value={mode}>
                {mode}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
        <FieldError errors={[errors.ssl_mode]} />
      </Field>
    </FieldGroup>
  )
}
