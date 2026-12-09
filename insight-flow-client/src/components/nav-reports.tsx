"use client"

import { useState } from "react"
import { useRouter } from "next/navigation"
import { ChevronRightIcon, LoaderCircleIcon, PlusIcon } from "lucide-react"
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
  SidebarMenuItem,
  useSidebar,
} from "@/components/ui/sidebar"
import { NavSharedReportItems } from "@/components/nav-shared-report-items"
import { NavReportItem } from "@/features/reports/components/nav-report-item"
import { useIsLoggedIn } from "@/features/auth/hooks/use-is-logged-in"
import {
  useReportMutations,
  useReports,
} from "@/features/reports/hooks/use-reports"
import { cn } from "@/lib/utils"

type NavReportsProps = {
  shareMode?: boolean
}

export function NavReports({ shareMode = false }: NavReportsProps) {
  const router = useRouter()
  const { setOpenMobile } = useSidebar()
  const [open, setOpen] = useState(true)
  const [createOpen, setCreateOpen] = useState(false)
  const [title, setTitle] = useState("")
  const { isLoggedIn, isPending } = useIsLoggedIn()
  const { data: reports = [], isLoading, isError } = useReports(!shareMode)
  const { create } = useReportMutations()
  const creating = create.isPending
  const showLoading = !shareMode && (isPending || (isLoggedIn && isLoading))

  const createReport = async () => {
    const nextTitle = title.trim() || "Untitled report"
    try {
      const report = await create.mutateAsync({ title: nextTitle })
      setCreateOpen(false)
      setTitle("")
      setOpen(true)
      setOpenMobile(false)
      toast.success("Report created")
      router.push(`/app/reports/${report.id}`)
    } catch {
      toast.error("Could not create report")
    }
  }

  return (
    <Collapsible open={open} onOpenChange={setOpen} className="group/collapsible">
      <SidebarGroup
        data-tour="nav-reports"
        className="group-data-[collapsible=icon]:hidden"
      >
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

        {!shareMode && isLoggedIn ? (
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
        ) : null}

        <CollapsibleContent>
          {shareMode ? (
            <NavSharedReportItems />
          ) : (
            <SidebarMenu>
              {showLoading ? (
                <SidebarMenuItem>
                  <span className="flex items-center gap-2 px-2 text-xs text-muted-foreground">
                    <LoaderCircleIcon className="size-3.5 animate-spin" />
                    Loading…
                  </span>
                </SidebarMenuItem>
              ) : !isLoggedIn ? (
                <SidebarMenuItem>
                  <span className="px-2 text-xs text-muted-foreground">
                    Sign in to see your reports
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
                reports.map((report) => (
                  <NavReportItem key={report.id} report={report} />
                ))
              )}
            </SidebarMenu>
          )}
        </CollapsibleContent>
      </SidebarGroup>
    </Collapsible>
  )
}
