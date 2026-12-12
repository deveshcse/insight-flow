import Link from "next/link"
import { DatabaseIcon, PlusIcon } from "lucide-react"

import { NavConversations } from "@/components/nav-conversations"
import { NavReports } from "@/components/nav-reports"
import { User } from "@/components/user"
import { SiteLogo } from "@/components/site-logo"
import { Button } from "@/components/ui/button"
import {
  Sidebar,
  SidebarContent,
  SidebarFooter,
  SidebarHeader,
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
} from "@/components/ui/sidebar"

type AppSidebarProps = React.ComponentProps<typeof Sidebar> & {
  /** Share links reuse this shell and only hide private actions/lists. */
  mode?: "app" | "share"
}

/** Server-rendered dashboard sidebar shell; lists and user menu stay client. */
export function AppSidebar({ mode = "app", ...props }: AppSidebarProps) {
  const isShare = mode === "share"

  return (
    <Sidebar variant="inset" {...props}>
      <SidebarHeader>
        <SidebarMenu>
          <SidebarMenuItem>
            <SidebarMenuButton size="lg" asChild>
              <Link href={isShare ? "/" : "/app"}>
                <SiteLogo markClassName="size-8" />
              </Link>
            </SidebarMenuButton>
          </SidebarMenuItem>
        </SidebarMenu>
        <Button
          asChild
          className="w-full justify-start gap-2"
          variant="outline"
          size="sm"
        >
          <Link href="/app">
            <PlusIcon />
            {isShare ? "Open InsightFlow" : "New chat"}
          </Link>
        </Button>
      </SidebarHeader>
      <SidebarContent>
        {!isShare ? (
          <SidebarMenu>
            <SidebarMenuItem>
              <SidebarMenuButton asChild>
                <Link href="/app/data-sources">
                  <DatabaseIcon />
                  <span>Data sources</span>
                </Link>
              </SidebarMenuButton>
            </SidebarMenuItem>
          </SidebarMenu>
        ) : null}
        <NavReports shareMode={isShare} />
        <NavConversations shareMode={isShare} />
      </SidebarContent>
      <SidebarFooter>
        <User />
      </SidebarFooter>
    </Sidebar>
  )
}
