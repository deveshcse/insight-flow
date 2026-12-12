import { DataSourceDetail } from "@/features/data-sources/components/data-source-detail"

type PageProps = {
  params: Promise<{ dataSourceId: string }>
}

export default async function DataSourceDetailPage({ params }: PageProps) {
  const { dataSourceId } = await params
  return <DataSourceDetail dataSourceId={dataSourceId} />
}
