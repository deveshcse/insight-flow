import { DashboardHeader } from "@/components/dashboard-header"
import { ShareSidebar } from "@/components/share-sidebar"
import {
  SidebarInset,
  SidebarProvider,
} from "@/components/ui/sidebar"
import { BootstrapSession } from "@/features/auth/components/bootstrap-session"

/**
 * Dashboard-like chrome for share links.
 * Uses ShareSidebar (no private chat/report lists) and soft auth (no redirect).
 */
export default function ShareLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <SidebarProvider>
      <BootstrapSession />
      <ShareSidebar />
      <SidebarInset className="relative min-h-0 overflow-hidden md:h-[calc(100svh-1rem)]">
        <div className="absolute inset-0 flex flex-col overflow-hidden">
          <DashboardHeader />
          <div className="relative min-h-0 flex-1 overflow-hidden">
            {children}
          </div>
        </div>
      </SidebarInset>
    </SidebarProvider>
  )
}
