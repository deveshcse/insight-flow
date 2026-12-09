"use client"

import { SidebarTrigger } from "@/components/ui/sidebar"
import { AdminUsageBreakdowns } from "@/features/admin/components/admin-usage-breakdowns"
import { AdminUsageRunsTable } from "@/features/admin/components/admin-usage-runs-table"
import { AdminUsageSummaryCards } from "@/features/admin/components/admin-usage-summary-cards"
import { AdminUsageUsersTable } from "@/features/admin/components/admin-usage-users-table"

export function AdminUsagePage() {
  return (
    <div className="flex h-full min-h-0 flex-col">
      <header className="flex h-14 shrink-0 items-center gap-2 border-b px-4">
        <SidebarTrigger className="-ml-1" />
        <div>
          <h1 className="text-sm font-medium">Usage & COGS</h1>
          <p className="text-xs text-muted-foreground">
            Per-ask and per-user cost signals for subscription pricing
          </p>
        </div>
      </header>
      <div className="min-h-0 flex-1 space-y-4 overflow-auto p-4">
        <AdminUsageSummaryCards />
        <AdminUsageBreakdowns />
        <section className="overflow-hidden rounded-lg border bg-background">
          <div className="border-b px-3 py-2 text-sm font-medium">
            Usage by user
          </div>
          <AdminUsageUsersTable />
        </section>
        <section className="overflow-hidden rounded-lg border bg-background">
          <div className="border-b px-3 py-2 text-sm font-medium">
            Recent asks (question-level)
          </div>
          <AdminUsageRunsTable />
        </section>
      </div>
    </div>
  )
}
