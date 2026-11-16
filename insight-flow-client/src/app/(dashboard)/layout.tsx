import { AppSidebar } from "@/components/app-sidebar"
import {
  SidebarInset,
  SidebarProvider,
} from "@/components/ui/sidebar"
import { RestoreSession } from "@/features/auth/components/restore-session"

export default function DashboardLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <RestoreSession>
      <SidebarProvider>
        <AppSidebar />
        <SidebarInset className="relative min-h-0 overflow-hidden md:h-[calc(100svh-1rem)]">
          <div className="absolute inset-0 overflow-hidden">{children}</div>
        </SidebarInset>
      </SidebarProvider>
    </RestoreSession>
  )
}
