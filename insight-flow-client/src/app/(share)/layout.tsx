import { AppSidebar } from "@/components/app-sidebar"
import { CloseMobileSidebarOnNavigate } from "@/components/close-mobile-sidebar-on-navigate"
import { DashboardHeader } from "@/components/dashboard-header"
import {
  SidebarInset,
  SidebarProvider,
} from "@/components/ui/sidebar"
import { BootstrapSession } from "@/features/auth/components/bootstrap-session"

/**
 * Dashboard chrome for share links.
 * Reuses AppSidebar (Reports + Conversations) with shareMode; soft auth (no redirect).
 */
export default function ShareLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <SidebarProvider>
      <CloseMobileSidebarOnNavigate />
      <BootstrapSession />
      <AppSidebar mode="share" />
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
