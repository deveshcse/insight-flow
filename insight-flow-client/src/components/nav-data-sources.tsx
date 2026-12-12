"use client"

import Link from "next/link"
import { usePathname } from "next/navigation"
import { DatabaseIcon } from "lucide-react"

import {
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
} from "@/components/ui/sidebar"

/** Top-level Data sources nav with active state for list + detail routes. */
export function NavDataSources() {
  const pathname = usePathname()
  const isActive =
    pathname === "/app/data-sources" ||
    pathname.startsWith("/app/data-sources/")

  return (
    <SidebarMenu>
      <SidebarMenuItem>
        <SidebarMenuButton asChild isActive={isActive}>
          <Link href="/app/data-sources">
            <DatabaseIcon />
            <span>Data sources</span>
          </Link>
        </SidebarMenuButton>
      </SidebarMenuItem>
    </SidebarMenu>
  )
}
