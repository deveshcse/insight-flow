"use client"

import Link from "next/link"
import { useState } from "react"
import { DatabaseIcon, PlusIcon, Trash2Icon } from "lucide-react"
import { toast } from "sonner"

import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import {
  useCreateDataSource,
  useDataSources,
  useDeleteDataSource,
} from "@/features/data-sources/hooks/use-data-sources"

export function DataSourcesPage() {
  const { data: sources = [], isLoading } = useDataSources()
  const createSource = useCreateDataSource()
  const deleteSource = useDeleteDataSource()
  const [open, setOpen] = useState(false)
  const [form, setForm] = useState({
    name: "",
    host: "localhost",
    port: "5432",
    database_name: "",
    username: "",
    password: "",
    ssl_mode: "prefer",
  })

  const submit = (event: React.FormEvent) => {
    event.preventDefault()
    createSource.mutate(
      {
        name: form.name.trim(),
        host: form.host.trim(),
        port: Number(form.port) || 5432,
        database_name: form.database_name.trim(),
        username: form.username.trim(),
        password: form.password,
        ssl_mode: form.ssl_mode.trim() || "prefer",
        engine: "postgres",
      },
      {
        onSuccess: () => {
          toast.success("Data source connected")
          setOpen(false)
          setForm({
            name: "",
            host: "localhost",
            port: "5432",
            database_name: "",
            username: "",
            password: "",
            ssl_mode: "prefer",
          })
        },
        onError: () => toast.error("Could not create data source"),
      }
    )
  }

  return (
    <div className="mx-auto flex w-full max-w-3xl flex-col gap-8 p-6">
      <div className="flex items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">Data sources</h1>
          <p className="mt-1 text-sm text-muted-foreground">
            Connect Postgres databases for scheduled reports.
          </p>
        </div>
        <Button type="button" size="sm" onClick={() => setOpen((v) => !v)}>
          <PlusIcon />
          Connect
        </Button>
      </div>

      {open ? (
        <form onSubmit={submit} className="grid gap-3 border-t border-border/60 pt-6">
          {(
            [
              ["name", "Name"],
              ["host", "Host"],
              ["port", "Port"],
              ["database_name", "Database"],
              ["username", "Username"],
              ["password", "Password"],
              ["ssl_mode", "SSL mode"],
            ] as const
          ).map(([key, label]) => (
            <div key={key} className="grid gap-1.5">
              <Label htmlFor={key}>{label}</Label>
              <Input
                id={key}
                type={key === "password" ? "password" : "text"}
                value={form[key]}
                onChange={(e) =>
                  setForm((prev) => ({ ...prev, [key]: e.target.value }))
                }
                required={key !== "ssl_mode"}
              />
            </div>
          ))}
          <Button type="submit" disabled={createSource.isPending}>
            {createSource.isPending ? "Saving…" : "Save Postgres source"}
          </Button>
        </form>
      ) : null}

      <div className="grid gap-3">
        {isLoading ? (
          <p className="text-sm text-muted-foreground">Loading…</p>
        ) : sources.length === 0 ? (
          <p className="text-sm text-muted-foreground">
            No data sources yet. Connect a Postgres database to get started.
          </p>
        ) : (
          sources.map((source) => (
            <div
              key={source.id}
              className="flex items-center justify-between gap-3 border-b border-border/50 py-3"
            >
              <Link
                href={`/app/data-sources/${source.id}`}
                className="flex min-w-0 items-center gap-3 hover:opacity-80"
              >
                <DatabaseIcon className="size-4 shrink-0 text-muted-foreground" />
                <div className="min-w-0">
                  <p className="truncate font-medium">{source.name}</p>
                  <p className="truncate text-xs text-muted-foreground">
                    {source.username}@{source.host}:{source.port}/
                    {source.database_name}
                  </p>
                </div>
              </Link>
              <Button
                type="button"
                variant="ghost"
                size="icon"
                onClick={() =>
                  deleteSource.mutate(source.id, {
                    onSuccess: () => toast.success("Deleted"),
                    onError: () => toast.error("Delete failed"),
                  })
                }
              >
                <Trash2Icon />
              </Button>
            </div>
          ))
        )}
      </div>
    </div>
  )
}
