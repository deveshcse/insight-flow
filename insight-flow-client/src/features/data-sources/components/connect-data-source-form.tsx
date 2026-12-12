"use client"

import { useForm } from "react-hook-form"
import { zodResolver } from "@hookform/resolvers/zod"
import { toast } from "sonner"

import { Button } from "@/components/ui/button"
import { Field, FieldError, FieldGroup, FieldLabel } from "@/components/ui/field"
import { Input } from "@/components/ui/input"
import { useCreateDataSource } from "@/features/data-sources/hooks/use-data-sources"
import {
  connectDataSourceSchema,
  type ConnectDataSourceInput,
} from "@/features/data-sources/schemas"

const DEFAULTS: ConnectDataSourceInput = {
  name: "",
  host: "localhost",
  port: 5432,
  database_name: "",
  username: "",
  password: "",
  ssl_mode: "prefer",
}

type ConnectDataSourceFormProps = {
  onSuccess?: () => void
}

export function ConnectDataSourceForm({ onSuccess }: ConnectDataSourceFormProps) {
  const createSource = useCreateDataSource()
  const form = useForm<ConnectDataSourceInput>({
    resolver: zodResolver(connectDataSourceSchema),
    defaultValues: DEFAULTS,
  })

  const onSubmit = form.handleSubmit((values) => {
    createSource.mutate(
      {
        ...values,
        ssl_mode: values.ssl_mode.trim() || "prefer",
        engine: "postgres",
      },
      {
        onSuccess: () => {
          toast.success("Data source connected")
          form.reset(DEFAULTS)
          onSuccess?.()
        },
        onError: () => toast.error("Could not create data source"),
      }
    )
  })

  return (
    <form onSubmit={onSubmit} className="grid gap-3 border-t border-border/60 pt-6">
      <FieldGroup>
        {(
          [
            ["name", "Name", "text", false],
            ["host", "Host", "text", false],
            ["port", "Port", "number", true],
            ["database_name", "Database", "text", false],
            ["username", "Username", "text", false],
            ["password", "Password", "password", false],
            ["ssl_mode", "SSL mode", "text", false],
          ] as const
        ).map(([name, label, type, asNumber]) => (
          <Field key={name} data-invalid={Boolean(form.formState.errors[name])}>
            <FieldLabel htmlFor={`connect-${name}`}>{label}</FieldLabel>
            <Input
              id={`connect-${name}`}
              type={type}
              aria-invalid={Boolean(form.formState.errors[name])}
              {...form.register(name, asNumber ? { valueAsNumber: true } : undefined)}
            />
            <FieldError errors={[form.formState.errors[name]]} />
          </Field>
        ))}
      </FieldGroup>
      <Button type="submit" disabled={createSource.isPending}>
        {createSource.isPending ? "Saving…" : "Save Postgres source"}
      </Button>
    </form>
  )
}
