"use client"

import Link from "next/link"

import { Button } from "@/components/ui/button"
import {
  SidebarMenu,
  SidebarMenuItem,
} from "@/components/ui/sidebar"

/** Sign-in CTAs for guests viewing the app chrome (e.g. shared chat). */
export function SidebarGuestFooter() {
  return (
    <SidebarMenu>
      <SidebarMenuItem>
        <div className="flex flex-col gap-2 px-1 py-1.5">
          <p className="px-1 text-xs text-muted-foreground">
            Sign in to keep your own chats and reports.
          </p>
          <Button asChild size="sm" className="w-full">
            <Link href="/login">Log in</Link>
          </Button>
          <Button asChild size="sm" variant="outline" className="w-full">
            <Link href="/register">Get started</Link>
          </Button>
        </div>
      </SidebarMenuItem>
    </SidebarMenu>
  )
}
