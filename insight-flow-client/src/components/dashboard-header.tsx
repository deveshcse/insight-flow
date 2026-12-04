import { DashboardHeaderTitle } from "@/components/dashboard-header-title"
import { Separator } from "@/components/ui/separator"
import { SidebarTrigger } from "@/components/ui/sidebar"
import { DASHBOARD_HEADER_ACTIONS_ID } from "@/features/dashboard/store/header-store"

/** Server-rendered dashboard header shell; only the title leaf is client. */
export function DashboardHeader() {
  return (
    <header className="flex h-14 shrink-0 items-center gap-2 border-b px-4">
      <SidebarTrigger className="-ms-1" />
      <Separator orientation="vertical" className="me-2" />
      <DashboardHeaderTitle />
      <div
        id={DASHBOARD_HEADER_ACTIONS_ID}
        className="flex shrink-0 items-center empty:hidden"
      />
    </header>
  )
}
