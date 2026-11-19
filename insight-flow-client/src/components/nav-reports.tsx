"use client"

import { useState } from "react"
import Link from "next/link"
import { usePathname, useRouter } from "next/navigation"
import {
  ChevronRightIcon,
  FileBarChartIcon,
  LoaderCircleIcon,
  PlusIcon,
} from "lucide-react"
import { toast } from "sonner"

import { Button } from "@/components/ui/button"
import {
  Collapsible,
  CollapsibleContent,
  CollapsibleTrigger,
} from "@/components/ui/collapsible"
import { Input } from "@/components/ui/input"
import {
  Popover,
  PopoverContent,
  PopoverTrigger,
} from "@/components/ui/popover"
import {
  SidebarGroup,
  SidebarGroupAction,
  SidebarGroupLabel,
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
} from "@/components/ui/sidebar"
import {
  useReportMutations,
  useReports,
} from "@/features/reports/hooks/use-reports"
import { cn } from "@/lib/utils"

export function NavReports() {
  const pathname = usePathname()
  const router = useRouter()
  const [open, setOpen] = useState(true)
  const [createOpen, setCreateOpen] = useState(false)
  const [title, setTitle] = useState("")
  const { data: reports = [], isLoading, isError } = useReports()
  const { create } = useReportMutations()
  const creating = create.isPending

  const createReport = async () => {
    const nextTitle = title.trim() || "Untitled report"
    try {
      const report = await create.mutateAsync({ title: nextTitle })
      setCreateOpen(false)
      setTitle("")
      setOpen(true)
      toast.success("Report created")
      router.push(`/app/reports/${report.id}`)
    } catch {
      toast.error("Could not create report")
    }
  }

  return (
    <Collapsible open={open} onOpenChange={setOpen} className="group/collapsible">
      <SidebarGroup className="group-data-[collapsible=icon]:hidden">
        <SidebarGroupLabel asChild>
          <CollapsibleTrigger className="flex w-full items-center gap-1 hover:text-sidebar-foreground">
            <ChevronRightIcon
              className={cn(
                "size-3.5 shrink-0 transition-transform",
                open && "rotate-90"
              )}
            />
            <span className="truncate">Reports</span>
          </CollapsibleTrigger>
        </SidebarGroupLabel>

        <Popover
          open={createOpen}
          onOpenChange={(next) => {
            if (creating) return
            setCreateOpen(next)
            if (!next) setTitle("")
          }}
        >
          <PopoverTrigger asChild>
            <SidebarGroupAction title="New report" aria-label="New report">
              {creating ? (
                <LoaderCircleIcon className="animate-spin" />
              ) : (
                <PlusIcon />
              )}
            </SidebarGroupAction>
          </PopoverTrigger>
          <PopoverContent align="start" side="right" className="w-64 gap-2 p-3">
            <p className="text-xs font-medium">New report</p>
            <Input
              value={title}
              onChange={(event) => setTitle(event.target.value)}
              placeholder="Report name"
              disabled={creating}
              autoFocus
              onKeyDown={(event) => {
                if (event.key === "Enter") {
                  event.preventDefault()
                  void createReport()
                }
              }}
            />
            <Button
              type="button"
              size="sm"
              className="w-full gap-1.5"
              disabled={creating}
              onClick={() => void createReport()}
            >
              {creating ? (
                <LoaderCircleIcon className="size-3.5 animate-spin" />
              ) : null}
              {creating ? "Creating…" : "Create"}
            </Button>
          </PopoverContent>
        </Popover>

        <CollapsibleContent>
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
                  No reports yet — use +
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
        </CollapsibleContent>
      </SidebarGroup>
    </Collapsible>
  )
}
