import type { ReactNode } from "react"

type DataSourceEmptyStateProps = {
  title: string
  description: string
  action?: ReactNode
}

export function DataSourceEmptyState({
  title,
  description,
  action,
}: DataSourceEmptyStateProps) {
  return (
    <div className="flex flex-col items-center justify-center gap-3 rounded-xl border border-dashed border-border px-4 py-10 text-center">
      <div className="space-y-1">
        <p className="text-sm font-medium">{title}</p>
        <p className="max-w-md text-sm text-muted-foreground">{description}</p>
      </div>
      {action}
    </div>
  )
}
