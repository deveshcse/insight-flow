import { AppSidebar } from "@/components/app-sidebar"
import { CloseMobileSidebarOnNavigate } from "@/components/close-mobile-sidebar-on-navigate"
import { DashboardHeader } from "@/components/dashboard-header"
import {
  SidebarInset,
  SidebarProvider,
} from "@/components/ui/sidebar"
import { RestoreSession } from "@/features/auth/components/restore-session"
import { TermsAcceptanceGate } from "@/features/auth/components/terms-acceptance-gate"
import { ProductTourHost } from "@/features/product-tour/product-tour-host"

export default function DashboardLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <SidebarProvider>
      <CloseMobileSidebarOnNavigate />
      <RestoreSession />
      <TermsAcceptanceGate />
      <ProductTourHost />
      <AppSidebar />
      <SidebarInset className="relative min-h-0 min-w-0 overflow-hidden md:h-[calc(100svh-1rem)]">
        <div className="absolute inset-0 flex min-w-0 flex-col overflow-hidden">
          <DashboardHeader />
          <div className="relative min-h-0 min-w-0 flex-1 overflow-hidden">
            {children}
          </div>
        </div>
      </SidebarInset>
    </SidebarProvider>
  )
}
