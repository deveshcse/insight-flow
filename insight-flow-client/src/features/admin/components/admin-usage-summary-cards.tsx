"use client"

import { Skeleton } from "@/components/ui/skeleton"
import { useAdminUsageSummary } from "@/features/admin/hooks/use-admin-usage"
import {
  formatCount,
  formatUsd,
} from "@/features/admin/lib/usage-format"

function MetricCard({
  label,
  value,
  hint,
}: {
  label: string
  value: string
  hint?: string
}) {
  return (
    <div className="rounded-lg border bg-background p-3">
      <div className="text-xs text-muted-foreground">{label}</div>
      <div className="mt-1 text-lg font-semibold tracking-tight">{value}</div>
      {hint ? (
        <div className="mt-0.5 text-[11px] text-muted-foreground">{hint}</div>
      ) : null}
    </div>
  )
}

export function AdminUsageSummaryCards() {
  const { data, isLoading, isError, error } = useAdminUsageSummary()

  if (isLoading) {
    return (
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        {Array.from({ length: 8 }).map((_, index) => (
          <Skeleton key={index} className="h-20 w-full" />
        ))}
      </div>
    )
  }

  if (isError) {
    return (
      <p className="text-sm text-destructive">
        {error instanceof Error ? error.message : "Failed to load usage summary"}
      </p>
    )
  }

  if (!data) return null

  return (
    <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
      <MetricCard label="Asks" value={formatCount(data.ask_count)} />
      <MetricCard
        label="Active users"
        value={formatCount(data.distinct_users)}
      />
      <MetricCard
        label="Server COGS"
        value={formatUsd(data.totals.server_cost_usd)}
        hint="True platform cost"
      />
      <MetricCard
        label="BYOK (user-paid)"
        value={formatUsd(data.totals.byok_cost_usd)}
        hint="Not your COGS"
      />
      <MetricCard
        label="Avg server / ask"
        value={formatUsd(data.avg_server_cost_usd)}
      />
      <MetricCard
        label="p50 server / ask"
        value={formatUsd(data.p50_server_cost_usd)}
      />
      <MetricCard
        label="p90 server / ask"
        value={formatUsd(data.p90_server_cost_usd)}
        hint="Price off the tail"
      />
      <MetricCard
        label="Chat / embed calls"
        value={`${formatCount(data.chat_call_count)} / ${formatCount(data.embed_call_count)}`}
        hint={`Tokens in/out: ${formatCount(data.input_tokens)} / ${formatCount(data.output_tokens)}`}
      />
    </div>
  )
}
