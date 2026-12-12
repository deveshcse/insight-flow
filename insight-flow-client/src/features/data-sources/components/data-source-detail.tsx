"use client"

import Link from "next/link"

import { Button } from "@/components/ui/button"
import {
  Tabs,
  TabsContent,
  TabsList,
  TabsTrigger,
} from "@/components/ui/tabs"
import { DataSourceConnectionSection } from "@/features/data-sources/components/data-source-connection-section"
import { DataSourceLoading } from "@/features/data-sources/components/data-source-loading"
import { DataSourceQueryError } from "@/features/data-sources/components/data-source-query-error"
import { DataSourceSchedulesSection } from "@/features/data-sources/components/data-source-schedules-section"
import { DataSourceSchemaSection } from "@/features/data-sources/components/data-source-schema-section"
import { useDataSource } from "@/features/data-sources/hooks/use-data-sources"
import { useDataSourceDetailTab } from "@/features/data-sources/hooks/use-data-source-detail-tab"
import { useDashboardHeader } from "@/features/dashboard/hooks/use-dashboard-header"
import type { DashboardHeaderCrumb } from "@/features/dashboard/store/header-store"

type DataSourceDetailProps = { dataSourceId: string }

const DATA_SOURCES_CRUMBS: DashboardHeaderCrumb[] = [
  { label: "Data sources", href: "/app/data-sources" },
]

export function DataSourceDetail({ dataSourceId }: DataSourceDetailProps) {
  const { data: source, isLoading, isError, error, refetch, isFetching } =
    useDataSource(dataSourceId)
  const { tab, setTab } = useDataSourceDetailTab()

  const headerTitle = isLoading
    ? "Loading…"
    : isError || !source
      ? "Data source"
      : source.name

  useDashboardHeader({
    title: headerTitle,
    crumbs: DATA_SOURCES_CRUMBS,
    busy: isLoading,
    fetching: !isLoading && isFetching && Boolean(source),
  })

  if (isLoading) {
    return (
      <div className="h-full min-h-0 min-w-0 overflow-x-hidden overflow-y-auto">
        <DataSourceLoading label="Loading data source…" />
      </div>
    )
  }

  if (isError || !source) {
    return (
      <div className="h-full min-h-0 min-w-0 overflow-x-hidden overflow-y-auto px-4 py-6 sm:px-6 lg:px-8">
        <DataSourceQueryError
          error={error}
          fallback="Data source not found."
          onRetry={() => void refetch()}
        />
        <Button asChild variant="outline" size="sm" className="mt-4">
          <Link href="/app/data-sources">Back to data sources</Link>
        </Button>
      </div>
    )
  }

  return (
    <div className="h-full min-h-0 min-w-0 overflow-x-hidden overflow-y-auto">
      <div className="flex w-full min-w-0 flex-col gap-6 px-4 py-6 sm:px-6 lg:px-8">
        <p className="min-w-0 break-all text-sm text-muted-foreground">
          {source.engine} · {source.username}@{source.host}:{source.port}/
          {source.database_name}
        </p>

        <Tabs
          value={tab}
          onValueChange={setTab}
          className="w-full min-w-0 gap-6"
        >
          <div className="max-w-full min-w-0 overflow-x-auto">
            <TabsList variant="line" aria-label="Data source sections">
              <TabsTrigger value="connection">Connection</TabsTrigger>
              <TabsTrigger value="schema">Schema</TabsTrigger>
              <TabsTrigger value="schedules">Schedules</TabsTrigger>
            </TabsList>
          </div>

          <TabsContent value="connection" className="w-full min-w-0">
            <DataSourceConnectionSection source={source} />
          </TabsContent>
          <TabsContent value="schema" className="w-full min-w-0">
            <DataSourceSchemaSection dataSourceId={dataSourceId} />
          </TabsContent>
          <TabsContent value="schedules" className="w-full min-w-0">
            <DataSourceSchedulesSection dataSourceId={dataSourceId} />
          </TabsContent>
        </Tabs>
      </div>
    </div>
  )
}
