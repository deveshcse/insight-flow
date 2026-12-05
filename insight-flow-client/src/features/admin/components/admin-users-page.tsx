"use client"

import { SidebarTrigger } from "@/components/ui/sidebar"
import { AdminUsersTable } from "@/features/admin/components/admin-users-table"

export function AdminUsersPage() {
  return (
    <div className="flex h-full min-h-0 flex-col">
      <header className="flex h-14 shrink-0 items-center gap-2 border-b px-4">
        <SidebarTrigger className="-ml-1" />
        <div>
          <h1 className="text-sm font-medium">Users</h1>
          <p className="text-xs text-muted-foreground">
            All registered accounts
          </p>
        </div>
      </header>
      <div className="min-h-0 flex-1 overflow-auto p-4">
        <div className="overflow-hidden rounded-lg border bg-background">
          <AdminUsersTable />
        </div>
      </div>
    </div>
  )
}
