"use client"

import Link from "next/link"
import { PlusIcon } from "lucide-react"

import { NavConversations } from "@/components/nav-conversations"
import { NavReports } from "@/components/nav-reports"
import { NavUser } from "@/components/nav-user"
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
import { useAuthStore } from "@/features/auth/store"

export function AppSidebar({ ...props }: React.ComponentProps<typeof Sidebar>) {
  const user = useAuthStore((state) => state.user)

  const sidebarUser = {
    name: user?.name?.trim() || user?.email?.split("@")[0] || "User",
    email: user?.email || "",
    avatar: "",
  }

  return (
    <Sidebar variant="inset" {...props}>
      <SidebarHeader>
        <SidebarMenu>
          <SidebarMenuItem>
            <SidebarMenuButton size="lg" asChild>
              <Link href="/app">
                <SiteLogo markClassName="size-8" />
              </Link>
            </SidebarMenuButton>
          </SidebarMenuItem>
        </SidebarMenu>
        <Button asChild className="w-full justify-start gap-2" variant="outline" size="sm">
          <Link href="/app">
            <PlusIcon />
            New chat
          </Link>
        </Button>
      </SidebarHeader>
      <SidebarContent>
        <NavReports />
        <NavConversations />
      </SidebarContent>
      <SidebarFooter>
        <NavUser user={sidebarUser} />
      </SidebarFooter>
    </Sidebar>
  )
}
