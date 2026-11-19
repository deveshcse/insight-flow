"use client"

import { useState } from "react"
import Link from "next/link"
import { usePathname } from "next/navigation"
import {
  DownloadIcon,
  FileBarChartIcon,
  MoreHorizontalIcon,
  Trash2Icon,
} from "lucide-react"

import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import {
  SidebarMenuAction,
  SidebarMenuButton,
  SidebarMenuItem,
  useSidebar,
} from "@/components/ui/sidebar"
import { DeleteReportDialog } from "@/features/reports/components/delete-report-dialog"
import { ExportReportDialog } from "@/features/reports/components/export-report-dialog"
import type { ReportSummary } from "@/features/reports/types"

type NavReportItemProps = {
  report: ReportSummary
}

export function NavReportItem({ report }: NavReportItemProps) {
  const pathname = usePathname()
  const { isMobile } = useSidebar()
  const [deleteOpen, setDeleteOpen] = useState(false)
  const [exportOpen, setExportOpen] = useState(false)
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
      <DropdownMenu>
        <DropdownMenuTrigger asChild>
          <SidebarMenuAction
            title="Report actions"
            aria-label={`Actions for ${report.title}`}
            className="aria-expanded:bg-muted"
          >
            <MoreHorizontalIcon />
            <span className="sr-only">More</span>
          </SidebarMenuAction>
        </DropdownMenuTrigger>
        <DropdownMenuContent
          className="w-48"
          side={isMobile ? "bottom" : "right"}
          align={isMobile ? "end" : "start"}
        >
          <DropdownMenuItem onSelect={() => setExportOpen(true)}>
            <DownloadIcon className="text-muted-foreground" />
            <span>Export</span>
          </DropdownMenuItem>
          <DropdownMenuSeparator />
          <DropdownMenuItem
            variant="destructive"
            onSelect={() => setDeleteOpen(true)}
          >
            <Trash2Icon />
            <span>Delete</span>
          </DropdownMenuItem>
        </DropdownMenuContent>
      </DropdownMenu>
      <ExportReportDialog
        reportId={report.id}
        reportTitle={report.title}
        open={exportOpen}
        onOpenChange={setExportOpen}
      />
      <DeleteReportDialog
        reportId={report.id}
        reportTitle={report.title}
        open={deleteOpen}
        onOpenChange={setDeleteOpen}
      />
    </SidebarMenuItem>
  )
}
