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
        <p className="px-6 py-6 text-sm text-muted-foreground">Loading…</p>
      </div>
    )
  }

  return (
    <div className="h-full min-h-0 overflow-y-auto">
      <div className="flex w-full flex-col gap-6 px-6 py-6 lg:px-8">
        <header className="flex flex-wrap items-end justify-between gap-4">
          <div className="min-w-0">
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
          </div>
        </header>

        <Tabs defaultValue="connection" className="w-full gap-6">
          <TabsList variant="line" aria-label="Data source sections">
            <TabsTrigger value="connection">Connection</TabsTrigger>
            <TabsTrigger value="schema">Schema</TabsTrigger>
            <TabsTrigger value="schedules">Schedules</TabsTrigger>
          </TabsList>

          <TabsContent value="connection" className="w-full">
            <DataSourceConnectionSection source={source} />
          </TabsContent>
          <TabsContent value="schema" className="w-full">
            <DataSourceSchemaSection dataSourceId={dataSourceId} />
          </TabsContent>
          <TabsContent value="schedules" className="w-full">
            <DataSourceSchedulesSection dataSourceId={dataSourceId} />
          </TabsContent>
        </Tabs>
      </div>
    </div>
  )
}
