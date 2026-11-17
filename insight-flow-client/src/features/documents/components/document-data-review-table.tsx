"use client"

import { useMemo, useState } from "react"
import {
  createColumnHelper,
  tableFeatures,
  useTable,
} from "@tanstack/react-table"
import { LoaderCircleIcon } from "lucide-react"

import { Button } from "@/components/ui/button"
import { Checkbox } from "@/components/ui/checkbox"
import {
  useDocumentRows,
  useSaveFileProfile,
} from "@/features/documents/hooks/use-documents"
import {
  applyStatusOverrides,
  type RowStatus,
} from "@/features/documents/lib/row-ranges"
import type {
  Document,
  DocumentProfile,
  DocumentRow,
} from "@/features/documents/types"
import { cn } from "@/lib/utils"

type DocumentDataReviewTableProps = {
  document: Document
  profile: DocumentProfile | null
  onProfileSaved: (document: Document) => void
}

type RowView = DocumentRow & { effective: RowStatus }

const features = tableFeatures({})
const helper = createColumnHelper<typeof features, RowView>()
const PAGE = 100

export function DocumentDataReviewTable({
  document,
  profile,
  onProfileSaved,
}: DocumentDataReviewTableProps) {
  const [offset, setOffset] = useState(0)
  const [overrides, setOverrides] = useState<Record<number, RowStatus>>({})
  const rowsQuery = useDocumentRows(document.id, offset, PAGE, true)
  const saveProfile = useSaveFileProfile()

  const page = rowsQuery.data
  const data = useMemo<RowView[]>(() => {
    return (page?.rows || []).map((row) => ({
      ...row,
      effective: overrides[row.row_index] ?? row.status,
    }))
  }, [page?.rows, overrides])

  const columns = useMemo(() => {
    const cols = page?.columns || []
    return helper.columns([
      helper.display({
        id: "keep",
        header: "Keep",
        cell: ({ row }) => {
          const item = row.original
          const kept = item.effective === "keep"
          return (
            <Checkbox
              checked={kept}
              onCheckedChange={(checked) => {
                setOverrides((prev) => ({
                  ...prev,
                  [item.row_index]: checked ? "keep" : "ignore",
                }))
              }}
              aria-label={`Keep row ${item.row_index}`}
            />
          )
        },
      }),
      helper.accessor("row_index", {
        header: "#",
        cell: ({ getValue }) => (
          <span className="font-mono text-xs text-muted-foreground">
            {getValue()}
          </span>
        ),
      }),
      ...cols.map((name) =>
        helper.accessor((row) => row.values[name], {
          id: name,
          header: name,
          cell: ({ getValue }) => {
            const value = getValue()
            const text =
              value == null || value === "" ? "—" : String(value)
            return (
              <span className="block max-w-[10rem] truncate" title={text}>
                {text}
              </span>
            )
          },
        })
      ),
    ])
  }, [page?.columns])

  const table = useTable({
    features,
    columns,
    data,
  })

  const dirty = Object.keys(overrides).length > 0
  const total = page?.total_rows ?? 0
  const canPrev = offset > 0
  const canNext = offset + PAGE < total

  function handleSave() {
    const fp = profile?.file_profile
    const usable = fp?.usable_row_ranges || []
    const ignored = fp?.ignored_row_ranges || []
    const next = applyStatusOverrides(total, usable, ignored, overrides)
    saveProfile.mutate(
      {
        documentId: document.id,
        payload: {
          usable_row_ranges: next.usable,
          ignored_row_ranges: next.ignored,
          analysis_status: next.usable.length
            ? next.ignored.length
              ? "partial"
              : "ready"
            : "blocked",
          needs_user_confirm: false,
          data_handling:
            page?.data_handling ||
            profile?.file_profile?.data_handling ||
            undefined,
        },
      },
      {
        onSuccess: (saved) => {
          setOverrides({})
          onProfileSaved(saved)
        },
      }
    )
  }

  if (rowsQuery.isLoading) {
    return (
      <div className="flex h-64 flex-col items-center justify-center gap-2 text-sm text-muted-foreground">
        <LoaderCircleIcon className="size-6 animate-spin" />
        Loading rows…
      </div>
    )
  }

  if (rowsQuery.isError || !page) {
    return (
      <div className="flex h-64 flex-col items-center justify-center gap-3 text-sm">
        <p className="text-destructive">Could not load rows.</p>
        <Button type="button" variant="outline" onClick={() => rowsQuery.refetch()}>
          Try again
        </Button>
      </div>
    )
  }

  return (
    <div className="flex min-h-0 flex-1 flex-col">
      <div className="flex shrink-0 flex-wrap items-center justify-between gap-2 border-b px-4 py-2 text-xs text-muted-foreground">
        <span>
          {page.kept.toLocaleString()} keep · {page.ignored.toLocaleString()}{" "}
          ignore · {total.toLocaleString()} rows
          {page.analysis_status ? ` · ${page.analysis_status}` : ""}
        </span>
        <div className="flex items-center gap-2">
          <Button
            type="button"
            variant="outline"
            size="sm"
            disabled={!canPrev || rowsQuery.isFetching}
            onClick={() => setOffset((o) => Math.max(0, o - PAGE))}
          >
            Prev
          </Button>
          <span className="tabular-nums">
            {offset + 1}–{Math.min(offset + PAGE, total)} / {total}
          </span>
          <Button
            type="button"
            variant="outline"
            size="sm"
            disabled={!canNext || rowsQuery.isFetching}
            onClick={() => setOffset((o) => o + PAGE)}
          >
            Next
          </Button>
          <Button
            type="button"
            size="sm"
            disabled={!dirty || saveProfile.isPending}
            onClick={handleSave}
          >
            {saveProfile.isPending ? (
              <LoaderCircleIcon className="animate-spin" />
            ) : null}
            Save row selection
          </Button>
        </div>
      </div>

      {page.data_handling ? (
        <p className="shrink-0 border-b px-4 py-2 text-xs text-muted-foreground wrap-break-words">
          {page.data_handling}
        </p>
      ) : null}

      <div className="min-h-0 flex-1 overflow-auto">
        <table className="w-max min-w-full border-collapse text-left text-xs">
          <thead className="sticky top-0 z-10 bg-background">
            {table.getHeaderGroups().map((group) => (
              <tr key={group.id} className="border-b">
                {group.headers.map((header) => (
                  <th
                    key={header.id}
                    className="whitespace-nowrap px-2 py-2 font-medium text-muted-foreground"
                  >
                    {header.isPlaceholder ? null : (
                      <table.FlexRender header={header} />
                    )}
                  </th>
                ))}
              </tr>
            ))}
          </thead>
          <tbody>
            {table.getRowModel().rows.map((row) => {
              const ignored = row.original.effective === "ignore"
              return (
                <tr
                  key={row.id}
                  className={cn(
                    "border-b",
                    ignored
                      ? "bg-destructive/10 text-muted-foreground line-through decoration-destructive/40"
                      : "bg-background"
                  )}
                >
                  {row.getAllCells().map((cell) => (
                    <td key={cell.id} className="px-2 py-1.5 align-middle">
                      <table.FlexRender cell={cell} />
                    </td>
                  ))}
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>
    </div>
  )
}
