"use client"

import Link from "next/link"
import { usePathname } from "next/navigation"
import { FileBarChartIcon, LoaderCircleIcon } from "lucide-react"

import {
  SidebarGroup,
  SidebarGroupLabel,
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
} from "@/components/ui/sidebar"
import { useReports } from "@/features/reports/hooks/use-reports"

export function NavReports() {
  const pathname = usePathname()
  const { data: reports = [], isLoading, isError } = useReports()

  return (
    <SidebarGroup className="group-data-[collapsible=icon]:hidden">
      <SidebarGroupLabel asChild>
        <Link href="/app/reports" className="hover:text-sidebar-foreground">
          Reports
        </Link>
      </SidebarGroupLabel>
      <SidebarMenu>
        {isLoading ? (
          <SidebarMenuItem>
            <span className="flex items-center gap-2 px-2 text-xs text-muted-foreground">
              <LoaderCircleIcon className="size-3.5 animate-spin" />
              Loading…
            </span>
          </SidebarMenuItem>
        ) : isError ? (
          <SidebarMenuItem>
            <span className="px-2 text-xs text-destructive">
              Could not load reports
            </span>
          </SidebarMenuItem>
        ) : reports.length === 0 ? (
          <SidebarMenuItem>
            <span className="px-2 text-xs text-muted-foreground">
              No reports yet
            </span>
          </SidebarMenuItem>
        ) : (
          reports.map((report) => {
            const href = `/app/reports/${report.id}`
            const active = pathname === href
            return (
              <SidebarMenuItem key={report.id}>
                <SidebarMenuButton
                  asChild
                  isActive={active}
                  tooltip={report.title}
                >
                  <Link href={href}>
                    <FileBarChartIcon />
                    <span className="truncate">{report.title}</span>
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
