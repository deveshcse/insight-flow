"use client"

import { SidebarTrigger } from "@/components/ui/sidebar"
import { AdminFeedbackTable } from "@/features/admin/components/admin-feedback-table"

export function AdminFeedbackPage() {
  return (
    <div className="flex h-full min-h-0 flex-col">
      <header className="flex h-14 shrink-0 items-center gap-2 border-b px-4">
        <SidebarTrigger className="-ml-1" />
        <div>
          <h1 className="text-sm font-medium">Feedback</h1>
          <p className="text-xs text-muted-foreground">
            Feedback on assistant answers
          </p>
        </div>
      </header>
      <div className="min-h-0 flex-1 overflow-auto p-4">
        <div className="overflow-hidden rounded-lg border bg-background">
          <AdminFeedbackTable />
        </div>
      </div>
    </div>
  )
}
