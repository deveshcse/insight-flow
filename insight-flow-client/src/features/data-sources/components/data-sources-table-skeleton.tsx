import { Skeleton } from "@/components/ui/skeleton"

const ROW_KEYS = ["a", "b", "c", "d", "e"] as const

export function DataSourcesTableSkeleton() {
  return (
    <div className="space-y-2" role="status" aria-label="Loading data sources">
      <Skeleton className="h-9 w-full" />
      {ROW_KEYS.map((key) => (
        <Skeleton key={key} className="h-12 w-full" />
      ))}
    </div>
  )
}
