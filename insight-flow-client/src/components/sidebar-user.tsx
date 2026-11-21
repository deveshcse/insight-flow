"use client"

import { NavUser } from "@/components/nav-user"
import { useAuthStore } from "@/features/auth/store"

/** Client footer user menu — reads the in-memory auth store. */
export function SidebarUser() {
  const user = useAuthStore((state) => state.user)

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
