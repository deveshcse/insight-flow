import { AppSidebar } from "@/components/app-sidebar"
import { Separator } from "@/components/ui/separator"
import {
  SidebarInset,
  SidebarProvider,
  SidebarTrigger,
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
        <SidebarInset className="overflow-hidden">
          <div className="flex h-12 shrink-0 items-center gap-2 border-b px-4">
            <SidebarTrigger className="-ml-1" />
            <Separator
              orientation="vertical"
              className="mr-2 data-vertical:h-4 data-vertical:self-auto"
            />
            <span className="text-sm text-muted-foreground">InsightFlow</span>
          </div>
          <div className="flex min-h-0 flex-1 flex-col overflow-hidden p-4 pt-0">
            {children}
          </div>
        </SidebarInset>
      </SidebarProvider>
    </RestoreSession>
  )
}
