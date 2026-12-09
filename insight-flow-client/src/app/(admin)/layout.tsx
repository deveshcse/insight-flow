import { AdminSidebar } from "@/features/admin/components/admin-sidebar"
import { RequireAdmin } from "@/features/admin/components/require-admin"
import { CloseMobileSidebarOnNavigate } from "@/components/close-mobile-sidebar-on-navigate"
import {
  SidebarInset,
  SidebarProvider,
} from "@/components/ui/sidebar"

export default function AdminLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <RequireAdmin>
      <SidebarProvider>
        <CloseMobileSidebarOnNavigate />
        <AdminSidebar />
        <SidebarInset className="relative min-h-0 overflow-hidden md:h-[calc(100svh-1rem)]">
          <div className="absolute inset-0 flex flex-col overflow-hidden">
            {children}
          </div>
        </SidebarInset>
      </SidebarProvider>
    </RequireAdmin>
  )
}
