"use client"

import { useState } from "react"
import Link from "next/link"
import { usePathname } from "next/navigation"
import { FileBarChartIcon, Trash2Icon } from "lucide-react"

import {
  SidebarMenuAction,
  SidebarMenuButton,
  SidebarMenuItem,
} from "@/components/ui/sidebar"
import { DeleteReportDialog } from "@/features/reports/components/delete-report-dialog"
import type { ReportSummary } from "@/features/reports/types"

type NavReportItemProps = {
  report: ReportSummary
}

export function NavReportItem({ report }: NavReportItemProps) {
  const pathname = usePathname()
  const [deleteOpen, setDeleteOpen] = useState(false)
  const href = `/app/reports/${report.id}`
  const active = pathname === href

  return (
    <SidebarMenuItem>
      <SidebarMenuButton asChild isActive={active} tooltip={report.title}>
        <Link href={href}>
          <FileBarChartIcon />
          <span className="truncate">{report.title}</span>
        </Link>
      </SidebarMenuButton>
      <SidebarMenuAction
        showOnHover
        title="Delete report"
        aria-label={`Delete ${report.title}`}
        className="text-muted-foreground hover:bg-destructive/10 hover:text-destructive"
        onClick={(event) => {
          event.preventDefault()
          event.stopPropagation()
          setDeleteOpen(true)
        }}
      >
        <Trash2Icon />
      </SidebarMenuAction>
      <DeleteReportDialog
        reportId={report.id}
        reportTitle={report.title}
        open={deleteOpen}
        onOpenChange={setDeleteOpen}
      />
    </SidebarMenuItem>
  )
}
