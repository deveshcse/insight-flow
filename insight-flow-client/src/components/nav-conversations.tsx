"use client"

import Link from "next/link"
import { usePathname } from "next/navigation"
import { MessageSquareIcon } from "lucide-react"

import {
  SidebarGroup,
  SidebarGroupLabel,
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
} from "@/components/ui/sidebar"
import { useConversations } from "@/features/analysis/hooks/use-conversations"
import { useIsLoggedIn } from "@/features/auth/hooks/use-is-logged-in"

export function NavConversations() {
  const pathname = usePathname()
  const { isLoggedIn, isPending } = useIsLoggedIn()
  const { data: conversations = [], isLoading, isError } = useConversations()
  const showLoading = isPending || (isLoggedIn && isLoading)

  return (
    <SidebarGroup className="group-data-[collapsible=icon]:hidden">
      <SidebarGroupLabel>Conversations</SidebarGroupLabel>
      <SidebarMenu>
        {showLoading ? (
          <SidebarMenuItem>
            <span className="px-2 text-xs text-muted-foreground">Loading…</span>
          </SidebarMenuItem>
        ) : !isLoggedIn ? (
          <SidebarMenuItem>
            <span className="px-2 text-xs text-muted-foreground">
              Sign in to see your chats
            </span>
          </SidebarMenuItem>
        ) : isError ? (
          <SidebarMenuItem>
            <span className="px-2 text-xs text-destructive">
              Could not load chats
            </span>
          </SidebarMenuItem>
        ) : conversations.length === 0 ? (
          <SidebarMenuItem>
            <span className="px-2 text-xs text-muted-foreground">
              No conversations yet
            </span>
          </SidebarMenuItem>
        ) : (
          conversations.map((conversation) => {
            const href = `/app/c/${conversation.id}`
            const active = pathname === href
            return (
              <SidebarMenuItem key={conversation.id}>
                <SidebarMenuButton asChild isActive={active} tooltip={conversation.title || "Chat"}>
                  <Link href={href}>
                    <MessageSquareIcon />
                    <span className="truncate">
                      {conversation.title || "Untitled chat"}
                    </span>
                  </Link>
                </SidebarMenuButton>
              </SidebarMenuItem>
            )
          })
        )}
      </SidebarMenu>
    </SidebarGroup>
  )
}
