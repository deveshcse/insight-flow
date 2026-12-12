"use client"

import { useState } from "react"
import { PlusIcon } from "lucide-react"
import { toast } from "sonner"

import { DashboardHeaderActions } from "@/components/dashboard-header-actions"
import { Button } from "@/components/ui/button"
import { ConnectDataSourceDialog } from "@/features/data-sources/components/connect-data-source-dialog"
import { DataSourceEmptyState } from "@/features/data-sources/components/data-source-empty-state"
import { DataSourceQueryError } from "@/features/data-sources/components/data-source-query-error"
import { DataSourcesTable } from "@/features/data-sources/components/data-sources-table"
import { DataSourcesTableSkeleton } from "@/features/data-sources/components/data-sources-table-skeleton"
import { DeleteDataSourceDialog } from "@/features/data-sources/components/delete-data-source-dialog"
import {
  useDataSources,
  useDeleteDataSource,
} from "@/features/data-sources/hooks/use-data-sources"
import { useDashboardHeader } from "@/features/dashboard/hooks/use-dashboard-header"
import { apiErrorMessage } from "@/lib/api-error-message"
import type { DataSource } from "@/features/data-sources/types"

export function DataSourcesPage() {
  const { data: sources = [], isLoading, isError, error, refetch } =
    useDataSources()
  const deleteSource = useDeleteDataSource()
  const [connectOpen, setConnectOpen] = useState(false)
  const [pendingDelete, setPendingDelete] = useState<DataSource | null>(null)

  useDashboardHeader({ title: "Data sources", busy: isLoading })

  const openConnect = () => setConnectOpen(true)

  return (
    <div className="h-full min-h-0 min-w-0 overflow-x-hidden overflow-y-auto">
      <DashboardHeaderActions>
        <Button type="button" size="sm" onClick={openConnect}>
          <PlusIcon />
          Connect
        </Button>
      </DashboardHeaderActions>

      <div className="flex w-full min-w-0 flex-col gap-8 px-4 py-6 sm:px-6 lg:px-8">
        <p className="text-sm text-muted-foreground">
          Connect Postgres databases for scheduled reports.
        </p>

        <ConnectDataSourceDialog
          open={connectOpen}
          onOpenChange={setConnectOpen}
        />

        <DeleteDataSourceDialog
          open={Boolean(pendingDelete)}
          name={pendingDelete?.name || ""}
          deleting={deleteSource.isPending}
          onOpenChange={(open) => {
            if (!open && !deleteSource.isPending) setPendingDelete(null)
          }}
          onConfirm={() => {
            if (!pendingDelete) return
            deleteSource.mutate(pendingDelete.id, {
              onSuccess: () => {
                toast.success("Deleted")
                setPendingDelete(null)
              },
              onError: (err) =>
                toast.error(apiErrorMessage(err, "Delete failed")),
            })
          }}
        />

        {isLoading ? (
          <DataSourcesTableSkeleton />
        ) : isError ? (
          <DataSourceQueryError
            error={error}
            fallback="Could not load data sources."
            onRetry={() => void refetch()}
          />
        ) : sources.length === 0 ? (
          <DataSourceEmptyState
            title="No data sources yet"
            description="Connect a Postgres database to schedule recurring reports."
            action={
              <Button type="button" size="sm" onClick={openConnect}>
                <PlusIcon />
                Connect
              </Button>
            }
          />
        ) : (
          <DataSourcesTable
            sources={sources}
            deleteDisabled={deleteSource.isPending}
            onDelete={setPendingDelete}
          />
        )}
      </div>
    </div>
  )
}
