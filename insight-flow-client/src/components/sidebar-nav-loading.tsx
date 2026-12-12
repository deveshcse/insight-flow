import { LoaderCircleIcon } from "lucide-react"

import { SidebarMenuItem } from "@/components/ui/sidebar"

/** Shared sidebar list loading row (reports + conversations). */
export function SidebarNavLoading({ label = "Loading…" }: { label?: string }) {
  return (
    <SidebarMenuItem>
      <span className="flex items-center gap-2 px-2 text-xs text-muted-foreground">
        <LoaderCircleIcon className="size-3.5 animate-spin" />
        {label}
      </span>
    </SidebarMenuItem>
  )
}
