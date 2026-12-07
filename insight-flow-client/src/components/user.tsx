"use client"

import { NavUser } from "@/components/nav-user"
import { SidebarGuestFooter } from "@/components/sidebar-guest-footer"
import { useIsLoggedIn } from "@/features/auth/hooks/use-is-logged-in"
import { useAuthStore } from "@/features/auth/store"

/** Client footer user menu — guest CTAs when no session. */
export function User() {
  const user = useAuthStore((state) => state.user)
  const { isLoggedIn, isPending } = useIsLoggedIn()

  if (isPending) {
    return (
      <div className="px-3 py-2 text-xs text-muted-foreground">Loading…</div>
    )
  }

  if (!isLoggedIn) {
    return <SidebarGuestFooter />
  }

  return (
    <NavUser
      user={{
        name: user?.name?.trim() || user?.email?.split("@")[0] || "User",
        email: user?.email || "",
        avatar: "",
      }}
    />
  )
}
