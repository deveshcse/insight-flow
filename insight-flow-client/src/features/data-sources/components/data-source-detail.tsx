"use client"

import Link from "next/link"

import {
  Tabs,
  TabsContent,
  TabsList,
  TabsTrigger,
} from "@/components/ui/tabs"
import { DataSourceConnectionSection } from "@/features/data-sources/components/data-source-connection-section"
import { DataSourceSchedulesSection } from "@/features/data-sources/components/data-source-schedules-section"
import { DataSourceSchemaSection } from "@/features/data-sources/components/data-source-schema-section"
import { useDataSource } from "@/features/data-sources/hooks/use-data-sources"

type DataSourceDetailProps = { dataSourceId: string }

export function DataSourceDetail({ dataSourceId }: DataSourceDetailProps) {
  const { data: source, isLoading } = useDataSource(dataSourceId)

  if (isLoading || !source) {
    return (
      <div className="h-full min-h-0 overflow-y-auto">
        <p className="p-6 text-sm text-muted-foreground">Loading…</p>
      </div>
    )
  }

  return (
    <div className="h-full min-h-0 overflow-y-auto">
      <div className="mx-auto flex w-full max-w-3xl flex-col gap-6 p-6">
        <header>
          <Link
            href="/app/data-sources"
            className="text-sm text-muted-foreground"
          >
            ← Data sources
          </Link>
          <h1 className="mt-2 text-2xl font-semibold tracking-tight">
            {source.name}
          </h1>
          <p className="mt-1 text-sm text-muted-foreground">
            {source.engine} · {source.username}@{source.host}:{source.port}/
            {source.database_name}
          </p>
        </header>

        <Tabs defaultValue="connection" className="gap-6">
          <TabsList variant="line" aria-label="Data source sections">
            <TabsTrigger value="connection">Connection</TabsTrigger>
            <TabsTrigger value="schema">Schema</TabsTrigger>
            <TabsTrigger value="schedules">Schedules</TabsTrigger>
          </TabsList>

          <TabsContent value="connection">
            <DataSourceConnectionSection source={source} />
          </TabsContent>
          <TabsContent value="schema">
            <DataSourceSchemaSection dataSourceId={dataSourceId} />
          </TabsContent>
          <TabsContent value="schedules">
            <DataSourceSchedulesSection dataSourceId={dataSourceId} />
          </TabsContent>
        </Tabs>
      </div>
    </div>
  )
}
