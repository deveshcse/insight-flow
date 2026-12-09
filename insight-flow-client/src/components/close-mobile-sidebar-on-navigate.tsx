"use client"

import { useEffect } from "react"
import { usePathname } from "next/navigation"

import { useSidebar } from "@/components/ui/sidebar"

/**
 * Mobile sidebar is a Sheet; keep it from staying open after nav so taps
 * feel like they worked. Closes on route change and on any in-app link click
 * (including portaled menus) while the sheet is open.
 */
export function CloseMobileSidebarOnNavigate() {
  const pathname = usePathname()
  const { isMobile, openMobile, setOpenMobile } = useSidebar()

  useEffect(() => {
    setOpenMobile(false)
  }, [pathname, setOpenMobile])

  useEffect(() => {
    if (!isMobile || !openMobile) return

    const closeOnLinkClick = (event: MouseEvent) => {
      const target = event.target
      if (!(target instanceof Element)) return
      const link = target.closest("a[href]")
      if (!link) return
      setOpenMobile(false)
    }

    document.addEventListener("click", closeOnLinkClick)
    return () => document.removeEventListener("click", closeOnLinkClick)
  }, [isMobile, openMobile, setOpenMobile])

  return null
}
