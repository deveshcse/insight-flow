"use client"

import { useEffect, useMemo, useState } from "react"
import { LoaderCircleIcon, RotateCcwIcon } from "lucide-react"

import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Checkbox } from "@/components/ui/checkbox"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import {
  Sheet,
  SheetContent,
  SheetDescription,
  SheetFooter,
  SheetHeader,
  SheetTitle,
} from "@/components/ui/sheet"
import { Textarea } from "@/components/ui/textarea"
import { DocumentDataReviewTable } from "@/features/documents/components/document-data-review-table"
import {
  usePrepareColumns,
  useSaveColumns,
} from "@/features/documents/hooks/use-documents"
import type {
  Document,
  DocumentColumn,
  DocumentProfile,
} from "@/features/documents/types"
import { cn } from "@/lib/utils"

type DocumentColumnReviewSheetProps = {
  open: boolean
  document: Document | null
  onOpenChange: (open: boolean) => void
  onSaved: (document: Document) => void
}

function cloneColumns(columns: DocumentColumn[]): DocumentColumn[] {
  return columns.map((column) => ({
    ...column,
    sample_values: [...(column.sample_values || [])],
  }))
}

function initialColumns(document: Document): DocumentColumn[] {
  if (document.columns_configured_at && document.columns?.length) {
    return cloneColumns(document.columns)
  }
  return []
}

export function DocumentColumnReviewSheet({
  open,
  document,
  onOpenChange,
  onSaved,
}: DocumentColumnReviewSheetProps) {
  return (
    <Sheet open={open} onOpenChange={onOpenChange}>
      {open && document ? (
        <ColumnReviewPanel
          key={document.id}
          document={document}
          onOpenChange={onOpenChange}
          onSaved={onSaved}
        />
      ) : null}
    </Sheet>
  )
}

type ColumnReviewPanelProps = {
  document: Document
  onOpenChange: (open: boolean) => void
  onSaved: (document: Document) => void
}

function ColumnReviewPanel({
  document,
  onOpenChange,
  onSaved,
}: ColumnReviewPanelProps) {
  const prepare = usePrepareColumns()
  const save = useSaveColumns()
  const isConfigured = Boolean(document.columns_configured_at)
  const [columns, setColumns] = useState(() => initialColumns(document))
  const [profile, setProfile] = useState<DocumentProfile | null>(
    () => document.profile
  )
  const [baseline, setBaseline] = useState(() =>
    JSON.stringify(initialColumns(document))
  )
  const [lastSaved, setLastSaved] = useState<Document | null>(
    isConfigured ? document : null
  )
  const [tab, setTab] = useState<"columns" | "data">("columns")

  function persistColumns(
    nextColumns: DocumentColumn[],
    nextProfile: DocumentProfile | null,
    { silent = false }: { silent?: boolean } = {}
  ) {
    const used = nextColumns.filter((c) => !c.is_ignored).length
    if (!nextColumns.length || used === 0) return

    save.mutate(
      {
        documentId: document.id,
        payload: {
          columns: nextColumns,
          profile: nextProfile,
        },
        silent,
      },
      {
        onSuccess: (saved) => {
          setLastSaved(saved)
          setBaseline(JSON.stringify(cloneColumns(saved.columns)))
          setColumns(cloneColumns(saved.columns))
          setProfile(saved.profile)
        },
      }
    )
  }

  useEffect(() => {
    if (isConfigured) return

    let cancelled = false
    prepare.mutate(document.id, {
      onSuccess: (result) => {
        if (cancelled) return
        const nextColumns = cloneColumns(result.columns)
        setColumns(nextColumns)
        setProfile(result.profile)
        // Auto-save prepared defaults so the file is immediately usable;
        // the sheet stays open for edits.
        persistColumns(nextColumns, result.profile, { silent: true })
      },
    })

    return () => {
      cancelled = true
    }
    // Mount-once prepare for this document panel (keyed by document.id).
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [document.id, isConfigured])

  const usedCount = useMemo(
    () => columns.filter((c) => !c.is_ignored).length,
    [columns]
  )
  const ignoredCount = columns.length - usedCount
  const isPreparing = prepare.isPending && columns.length === 0
  const isDirty = JSON.stringify(columns) !== baseline
  const canDone =
    columns.length > 0 &&
    usedCount > 0 &&
    !save.isPending &&
    !isPreparing &&
    (Boolean(lastSaved) || isConfigured)

  function updateColumn(position: number, patch: Partial<DocumentColumn>) {
    setColumns((prev) =>
      prev.map((column) =>
        column.position === position ? { ...column, ...patch } : column
      )
    )
  }

  function handleReProfile() {
    prepare.mutate(document.id, {
      onSuccess: (result) => {
        const nextColumns = cloneColumns(result.columns)
        setColumns(nextColumns)
        setProfile(result.profile)
        persistColumns(nextColumns, result.profile, { silent: true })
      },
    })
  }

  function handleDone() {
    if (!canDone && !isDirty) return
    if (isDirty) {
      save.mutate(
        {
          documentId: document.id,
          payload: {
            columns,
            profile,
          },
        },
        {
          onSuccess: (saved) => {
            onSaved(saved)
            onOpenChange(false)
          },
        }
      )
      return
    }
    const saved = lastSaved || document
    onSaved(saved)
    onOpenChange(false)
  }

  function handleCancel() {
    // Auto-save may already have configured the document; keep that.
    if (lastSaved) onSaved(lastSaved)
    onOpenChange(false)
  }

  return (
    <SheetContent
      side="right"
      className="w-full gap-0 overflow-hidden p-0 sm:max-w-5xl data-[side=right]:sm:max-w-5xl"
      showCloseButton
    >
      <SheetHeader className="shrink-0 border-b pr-12">
        <SheetTitle>Review data</SheetTitle>
        <SheetDescription className="wrap-break-words">
          Columns and row keep/ignore for {document.filename}. Structure is
          detected locally; confirm garbage rows in the Data tab.
        </SheetDescription>
      </SheetHeader>

      <div className="flex shrink-0 items-center gap-1 border-b px-4 py-2">
        <Button
          type="button"
          size="sm"
          variant={tab === "columns" ? "default" : "ghost"}
          onClick={() => setTab("columns")}
        >
          Columns
        </Button>
        <Button
          type="button"
          size="sm"
          variant={tab === "data" ? "default" : "ghost"}
          disabled={isPreparing || columns.length === 0}
          onClick={() => setTab("data")}
        >
          Data
        </Button>
        <div className="ml-auto flex items-center gap-2 text-xs text-muted-foreground">
          <span className="min-w-0 truncate">
            {isPreparing
              ? "Profiling structure + columns…"
              : `${usedCount} cols${
                  ignoredCount ? ` · ${ignoredCount} cols ignored` : ""
                }`}
            {profile ? ` · ${profile.row_count.toLocaleString()} rows` : null}
            {!isPreparing && profile?.file_profile
              ? ` · ${(
                  profile.file_profile.ignored_row_ranges || []
                ).reduce(
                  (n, r) => n + Math.max(0, (r.end || 0) - (r.start || 0)),
                  0
                ).toLocaleString()} rows ignored`
              : null}
            {!isPreparing && profile?.file_profile?.analysis_status
              ? ` · ${profile.file_profile.analysis_status}`
              : null}
          </span>
          <Button
            type="button"
            variant="ghost"
            size="sm"
            className="shrink-0"
            disabled={prepare.isPending}
            onClick={handleReProfile}
          >
            {prepare.isPending ? (
              <LoaderCircleIcon className="animate-spin" />
            ) : (
              <RotateCcwIcon />
            )}
            Re-run
          </Button>
        </div>
      </div>

      {!isPreparing && isConfigured && !profile?.file_profile ? (
        <div className="shrink-0 border-b px-4 py-2 text-xs text-amber-700 dark:text-amber-400">
          No structure profile yet. Click Re-run, then review the Data tab.
        </div>
      ) : null}

      <div
        className={cn(
          "min-h-0 min-w-0 flex-1",
          tab === "columns" ? "overflow-x-hidden overflow-y-auto" : "flex flex-col overflow-hidden"
        )}
      >
        {isPreparing ? (
          <div className="flex h-64 flex-col items-center justify-center gap-2 px-6 text-center text-sm text-muted-foreground">
            <LoaderCircleIcon className="size-6 animate-spin" />
            <p>
              Running structure detectors + a small sample profile, then column
              descriptions…
            </p>
            <p className="text-xs">Cached once and reused for every question.</p>
          </div>
        ) : prepare.isError && columns.length === 0 ? (
          <div className="flex h-64 flex-col items-center justify-center gap-3 px-6 text-center">
            <p className="text-sm text-destructive">
              Could not prepare columns for this file.
            </p>
            <Button type="button" variant="outline" onClick={handleReProfile}>
              Try again
            </Button>
          </div>
        ) : tab === "data" ? (
          <DocumentDataReviewTable
            document={lastSaved || document}
            profile={profile}
            onProfileSaved={(saved) => {
              setLastSaved(saved)
              setProfile(saved.profile)
              onSaved(saved)
            }}
          />
        ) : (
          <ul className="box-border flex w-full min-w-0 flex-col gap-3 p-4">
            {columns.map((column) => (
              <li
                key={`${column.position}-${column.original_name}`}
                className={
                  column.is_ignored
                    ? "box-border w-full min-w-0 rounded-lg border border-dashed border-border/80 bg-muted/40 p-3 opacity-80"
                    : "box-border w-full min-w-0 rounded-lg border border-border p-3"
                }
              >
                <div className="mb-2 flex min-w-0 flex-wrap items-center gap-2">
                  <span className="min-w-0 wrap-break-words font-medium text-foreground">
                    {column.original_name}
                  </span>
                  {column.dtype ? (
                    <Badge variant="secondary">{column.dtype}</Badge>
                  ) : null}
                  {column.role ? (
                    <Badge variant="outline">{column.role}</Badge>
                  ) : null}
                  {column.is_ignored ? (
                    <Badge variant="destructive">Ignored</Badge>
                  ) : (
                    <Badge>Used</Badge>
                  )}
                </div>

                <div className="grid min-w-0 gap-3 sm:grid-cols-2">
                  <div className="min-w-0 space-y-1.5">
                    <Label htmlFor={`display-${column.position}`}>
                      Display name
                    </Label>
                    <Input
                      id={`display-${column.position}`}
                      className="w-full max-w-full min-w-0"
                      value={column.display_name}
                      onChange={(event) =>
                        updateColumn(column.position, {
                          display_name: event.target.value,
                        })
                      }
                    />
                  </div>
                  <div className="flex min-w-0 items-end gap-2 pb-1">
                    <Checkbox
                      id={`ignore-${column.position}`}
                      checked={column.is_ignored}
                      onCheckedChange={(checked) =>
                        updateColumn(column.position, {
                          is_ignored: Boolean(checked),
                          ignore_reason: checked
                            ? column.ignore_reason ||
                              "Excluded from analysis by user"
                            : null,
                        })
                      }
                    />
                    <Label htmlFor={`ignore-${column.position}`}>
                      Ignore for analysis
                    </Label>
                  </div>
                </div>

                <div className="mt-3 min-w-0 space-y-1.5">
                  <Label htmlFor={`desc-${column.position}`}>Description</Label>
                  <Textarea
                    id={`desc-${column.position}`}
                    value={column.description || ""}
                    rows={2}
                    placeholder="What this column means…"
                    className="max-h-28 w-full max-w-full min-w-0 resize-y overflow-y-auto wrap-break-words field-sizing:fixed"
                    onChange={(event) =>
                      updateColumn(column.position, {
                        description: event.target.value || null,
                      })
                    }
                  />
                </div>

                {column.is_ignored ? (
                  <div className="mt-3 min-w-0 space-y-1.5">
                    <Label htmlFor={`reason-${column.position}`}>
                      Ignore reason
                    </Label>
                    <Textarea
                      id={`reason-${column.position}`}
                      value={column.ignore_reason || ""}
                      rows={2}
                      className="max-h-24 w-full max-w-full min-w-0 resize-y overflow-y-auto wrap-break-words field-sizing:fixed"
                      onChange={(event) =>
                        updateColumn(column.position, {
                          ignore_reason: event.target.value || null,
                        })
                      }
                    />
                  </div>
                ) : null}

                {column.sample_values?.length ? (
                  <p className="mt-2 truncate text-xs text-muted-foreground">
                    Samples:{" "}
                    {column.sample_values
                      .slice(0, 4)
                      .map((value) => String(value))
                      .join(", ")}
                  </p>
                ) : null}
              </li>
            ))}
          </ul>
        )}
      </div>

      <SheetFooter className="shrink-0 border-t sm:flex-row sm:justify-between">
        <p className="min-w-0 text-xs text-muted-foreground">
          Analysis uses kept rows and non-ignored columns.
          {save.isPending ? " Saving…" : lastSaved ? " Saved." : null}
        </p>
        <div className="flex shrink-0 gap-2">
          <Button type="button" variant="outline" onClick={handleCancel}>
            Cancel
          </Button>
          <Button
            type="button"
            disabled={!canDone || isPreparing}
            onClick={handleDone}
          >
            {save.isPending ? (
              <LoaderCircleIcon className="animate-spin" />
            ) : null}
            Done
          </Button>
        </div>
      </SheetFooter>
    </SheetContent>
  )
}
