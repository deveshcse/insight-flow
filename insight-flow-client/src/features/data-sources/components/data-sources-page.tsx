"use client"

import Link from "next/link"
import { useState } from "react"
import { DatabaseIcon, PlusIcon, Trash2Icon } from "lucide-react"
import { toast } from "sonner"

import { Button } from "@/components/ui/button"
import { ConnectDataSourceDialog } from "@/features/data-sources/components/connect-data-source-dialog"
import {
  useDataSources,
  useDeleteDataSource,
} from "@/features/data-sources/hooks/use-data-sources"

export function DataSourcesPage() {
  const { data: sources = [], isLoading } = useDataSources()
  const deleteSource = useDeleteDataSource()
  const [connectOpen, setConnectOpen] = useState(false)

  return (
    <div className="h-full min-h-0 overflow-y-auto">
      <div className="mx-auto flex w-full max-w-3xl flex-col gap-8 p-6">
        <div className="flex items-start justify-between gap-4">
          <div>
            <h1 className="text-2xl font-semibold tracking-tight">
              Data sources
            </h1>
            <p className="mt-1 text-sm text-muted-foreground">
              Connect Postgres databases for scheduled reports.
            </p>
          </div>
          <Button type="button" size="sm" onClick={() => setConnectOpen(true)}>
            <PlusIcon />
            Connect
          </Button>
        </div>

        <ConnectDataSourceDialog
          open={connectOpen}
          onOpenChange={setConnectOpen}
        />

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
    </div>
  )
}
