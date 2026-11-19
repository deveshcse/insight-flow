"use client"

import Link from "next/link"
import { useRouter } from "next/navigation"
import { Trash2Icon } from "lucide-react"
import { toast } from "sonner"

import { Button } from "@/components/ui/button"
import { ReportItemCard } from "@/features/reports/components/report-item-card"
import {
  useReport,
  useReportMutations,
} from "@/features/reports/hooks/use-reports"

type ReportShellProps = {
  reportId: string
}

export function ReportShell({ reportId }: ReportShellProps) {
  const router = useRouter()
  const { data, isLoading, isError } = useReport(reportId)
  const { removeReport } = useReportMutations()

  const onDelete = async () => {
    try {
      await removeReport.mutateAsync(reportId)
      toast.success("Report deleted")
      router.push("/app/reports")
    } catch {
      toast.error("Could not delete report")
    }
  }

  if (isLoading) {
    return (
      <div className="mx-auto w-full max-w-3xl px-4 py-10 text-sm text-muted-foreground">
        Loading report…
      </div>
    )
  }

  if (isError || !data) {
    return (
      <div className="mx-auto w-full max-w-3xl px-4 py-10">
        <p className="text-sm text-destructive">Report not found.</p>
        <Button asChild variant="outline" size="sm" className="mt-3">
          <Link href="/app/reports">Back to reports</Link>
        </Button>
      </div>
    )
  }

  return (
    <div className="mx-auto flex w-full max-w-3xl flex-col gap-6 px-4 py-8">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-xs uppercase tracking-wide text-muted-foreground">
            Report
          </p>
          <h1 className="text-xl font-semibold tracking-tight text-foreground">
            {data.title}
          </h1>
          <p className="mt-1 text-xs text-muted-foreground">
            {data.items.length} chart{data.items.length === 1 ? "" : "s"}
          </p>
        </div>
        <Button
          type="button"
          variant="outline"
          size="sm"
          className="gap-1.5 text-destructive hover:text-destructive"
          disabled={removeReport.isPending}
          onClick={() => void onDelete()}
        >
          <Trash2Icon className="size-3.5" />
          Delete report
        </Button>
      </div>

      {data.items.length === 0 ? (
        <p className="rounded-xl border border-dashed border-border px-4 py-10 text-center text-sm text-muted-foreground">
          No charts yet. Use <span className="font-medium">Add to Report</span>{" "}
          on a chat chart to add one.
        </p>
      ) : (
        <div className="flex flex-col gap-4">
          {data.items.map((item) => (
            <ReportItemCard key={item.id} reportId={reportId} item={item} />
          ))}
        </div>
      )}
    </div>
  )
}
