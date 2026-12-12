"use client"

import { useState } from "react"
import { LoaderCircleIcon } from "lucide-react"

import { Button } from "@/components/ui/button"
import { DataSourceEmptyState } from "@/features/data-sources/components/data-source-empty-state"
import { DataSourceLoading } from "@/features/data-sources/components/data-source-loading"
import { DataSourceQueryError } from "@/features/data-sources/components/data-source-query-error"
import { useDataSourceSchema } from "@/features/data-sources/hooks/use-data-sources"

type DataSourceSchemaSectionProps = {
  dataSourceId: string
}

export function DataSourceSchemaSection({
  dataSourceId,
}: DataSourceSchemaSectionProps) {
  const [loadSchema, setLoadSchema] = useState(false)
  const schemaQuery = useDataSourceSchema(dataSourceId, loadSchema)
  const tables = schemaQuery.data?.tables || []

  return (
    <section className="grid gap-6">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="text-lg font-medium">Schema</h2>
          <p className="mt-1 text-sm text-muted-foreground">
            Browse public tables available for scheduled SQL questions.
          </p>
        </div>
        <Button
          type="button"
          size="sm"
          variant="outline"
          disabled={schemaQuery.isFetching}
          onClick={() => {
            if (loadSchema) void schemaQuery.refetch()
            else setLoadSchema(true)
          }}
        >
          {schemaQuery.isFetching ? (
            <LoaderCircleIcon className="animate-spin" />
          ) : null}
          {schemaQuery.isFetching
            ? "Loading…"
            : loadSchema
              ? "Refresh"
              : "Load schema"}
        </Button>
      </div>

      {!loadSchema ? (
        <DataSourceEmptyState
          title="Schema not loaded"
          description="Load the public schema to see tables and columns."
          action={
            <Button
              type="button"
              size="sm"
              variant="outline"
              onClick={() => setLoadSchema(true)}
            >
              Load schema
            </Button>
          }
        />
      ) : schemaQuery.isLoading ? (
        <DataSourceLoading label="Loading schema…" />
      ) : schemaQuery.isError ? (
        <DataSourceQueryError
          error={schemaQuery.error}
          fallback="Could not load schema."
          onRetry={() => void schemaQuery.refetch()}
        />
      ) : tables.length === 0 ? (
        <DataSourceEmptyState
          title="No tables found"
          description="This database has no public base tables to browse."
        />
      ) : (
        <ul className="grid gap-x-8 gap-y-6 sm:grid-cols-2 xl:grid-cols-3">
          {tables.map((table) => (
            <li key={table.name} className="min-w-0">
              <p className="text-sm font-medium">{table.name}</p>
              <p className="mt-1 text-xs leading-relaxed text-muted-foreground">
                {table.columns.map((column) => column.name).join(", ")}
              </p>
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}
