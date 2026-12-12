import { Suspense } from "react"

import { DataSourceDetail } from "@/features/data-sources/components/data-source-detail"
import { DataSourceLoading } from "@/features/data-sources/components/data-source-loading"

type PageProps = {
  params: Promise<{ dataSourceId: string }>
}

export default async function DataSourceDetailPage({ params }: PageProps) {
  const { dataSourceId } = await params
  return (
    <Suspense
      fallback={
        <div className="h-full min-h-0 overflow-y-auto">
          <DataSourceLoading label="Loading data source…" />
        </div>
      }
    >
      <DataSourceDetail dataSourceId={dataSourceId} />
    </Suspense>
  )
}
