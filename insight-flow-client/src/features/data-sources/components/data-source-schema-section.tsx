"use client"

import { useState } from "react"

import { Button } from "@/components/ui/button"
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
          onClick={() => setLoadSchema(true)}
        >
          {schemaQuery.isFetching
            ? "Loading…"
            : loadSchema
              ? "Refresh"
              : "Load schema"}
        </Button>
      </div>

      {!loadSchema ? (
        <p className="text-sm text-muted-foreground">
          Schema is not loaded yet.
        </p>
      ) : schemaQuery.isLoading ? (
        <p className="text-sm text-muted-foreground">Loading schema…</p>
      ) : tables.length === 0 ? (
        <p className="text-sm text-muted-foreground">No tables found.</p>
      ) : (
        <ul className="grid gap-4">
          {tables.map((table) => (
            <li
              key={table.name}
              className="border-b border-border/50 pb-3 last:border-b-0"
            >
              <p className="text-sm font-medium">{table.name}</p>
              <p className="mt-1 text-xs text-muted-foreground">
                {table.columns.map((column) => column.name).join(", ")}
              </p>
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}
