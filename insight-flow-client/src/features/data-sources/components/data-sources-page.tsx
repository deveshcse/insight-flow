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
      <div className="flex w-full flex-col gap-8 px-6 py-6 lg:px-8">
        <div className="flex flex-wrap items-start justify-between gap-4">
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

        {isLoading ? (
          <p className="text-sm text-muted-foreground">Loading…</p>
        ) : sources.length === 0 ? (
          <p className="text-sm text-muted-foreground">
            No data sources yet. Connect a Postgres database to get started.
          </p>
        ) : (
          <div className="w-full overflow-x-auto">
            <table className="w-full min-w-[40rem] border-collapse text-left text-sm">
              <thead>
                <tr className="border-b border-border/60 text-muted-foreground">
                  <th className="py-2 pr-4 font-medium">Name</th>
                  <th className="py-2 pr-4 font-medium">Host</th>
                  <th className="py-2 pr-4 font-medium">Database</th>
                  <th className="py-2 pr-4 font-medium">User</th>
                  <th className="py-2 pr-4 font-medium">Last test</th>
                  <th className="py-2 font-medium">
                    <span className="sr-only">Actions</span>
                  </th>
                </tr>
              </thead>
              <tbody>
                {sources.map((source) => (
                  <tr
                    key={source.id}
                    className="border-b border-border/40 last:border-b-0"
                  >
                    <td className="py-3 pr-4">
                      <Link
                        href={`/app/data-sources/${source.id}`}
                        className="inline-flex items-center gap-2 font-medium hover:opacity-80"
                      >
                        <DatabaseIcon className="size-4 shrink-0 text-muted-foreground" />
                        {source.name}
                      </Link>
                    </td>
                    <td className="py-3 pr-4 text-muted-foreground">
                      {source.host}:{source.port}
                    </td>
                    <td className="py-3 pr-4 text-muted-foreground">
                      {source.database_name}
                    </td>
                    <td className="py-3 pr-4 text-muted-foreground">
                      {source.username}
                    </td>
                    <td className="py-3 pr-4 text-muted-foreground">
                      {source.last_tested_at
                        ? source.last_test_ok
                          ? "OK"
                          : "Failed"
                        : "—"}
                    </td>
                    <td className="py-3 text-right">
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
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  )
}
