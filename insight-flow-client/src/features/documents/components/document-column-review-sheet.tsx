"use client"

import { useEffect, useMemo, useState } from "react"
import { LoaderCircleIcon, RotateCcwIcon } from "lucide-react"

import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Checkbox } from "@/components/ui/checkbox"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { ScrollArea } from "@/components/ui/scroll-area"
import {
  Sheet,
  SheetContent,
  SheetDescription,
  SheetFooter,
  SheetHeader,
  SheetTitle,
} from "@/components/ui/sheet"
import { Textarea } from "@/components/ui/textarea"
import {
  usePrepareColumns,
  useSaveColumns,
} from "@/features/documents/hooks/use-documents"
import type {
  Document,
  DocumentColumn,
  DocumentProfile,
} from "@/features/documents/types"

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

export function DocumentColumnReviewSheet({
  open,
  document,
  onOpenChange,
  onSaved,
}: DocumentColumnReviewSheetProps) {
  const prepare = usePrepareColumns()
  const save = useSaveColumns()
  const [columns, setColumns] = useState<DocumentColumn[]>([])
  const [profile, setProfile] = useState<DocumentProfile | null>(null)
  const [preparedForId, setPreparedForId] = useState<string | null>(null)

  const isConfigured = Boolean(document?.columns_configured_at)
  const documentId = document?.id || null

  useEffect(() => {
    if (!open || !documentId || !document) return

    if (isConfigured && document.columns?.length) {
      setColumns(cloneColumns(document.columns))
      setProfile(document.profile)
      setPreparedForId(document.id)
      return
    }

    if (preparedForId === documentId && columns.length > 0) return

    prepare.mutate(documentId, {
      onSuccess: (result) => {
        setColumns(cloneColumns(result.columns))
        setProfile(result.profile)
        setPreparedForId(result.document_id)
      },
    })
    // Intentionally omit prepare/columns to avoid re-fetch loops.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open, documentId, isConfigured])

  const usedCount = useMemo(
    () => columns.filter((c) => !c.is_ignored).length,
    [columns]
  )
  const ignoredCount = columns.length - usedCount
  const isPreparing = prepare.isPending && preparedForId !== documentId
  const canSave = columns.length > 0 && usedCount > 0 && !save.isPending

  function updateColumn(
    position: number,
    patch: Partial<DocumentColumn>
  ) {
    setColumns((prev) =>
      prev.map((column) =>
        column.position === position ? { ...column, ...patch } : column
      )
    )
  }

  function handleReProfile() {
    if (!documentId) return
    prepare.mutate(documentId, {
      onSuccess: (result) => {
        setColumns(cloneColumns(result.columns))
        setProfile(result.profile)
        setPreparedForId(result.document_id)
      },
    })
  }

  function handleSave() {
    if (!documentId || !canSave) return
    save.mutate(
      {
        documentId,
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
  }

  return (
    <Sheet open={open} onOpenChange={onOpenChange}>
      <SheetContent
        side="right"
        className="w-full gap-0 p-0 sm:max-w-2xl"
        showCloseButton
      >
        <SheetHeader className="border-b">
          <SheetTitle>Review columns</SheetTitle>
          <SheetDescription>
            {document
              ? `Confirm names and descriptions for ${document.filename} before analysis.`
              : "Confirm column names and descriptions before analysis."}
          </SheetDescription>
        </SheetHeader>

        <div className="flex items-center justify-between gap-2 border-b px-4 py-2 text-xs text-muted-foreground">
          <span>
            {isPreparing
              ? "Profiling with sample rows…"
              : `${usedCount} used · ${ignoredCount} ignored`}
            {profile
              ? ` · ${profile.row_count.toLocaleString()} rows`
              : null}
          </span>
          <Button
            type="button"
            variant="ghost"
            size="sm"
            disabled={!documentId || prepare.isPending}
            onClick={handleReProfile}
          >
            {prepare.isPending ? (
              <LoaderCircleIcon className="animate-spin" />
            ) : (
              <RotateCcwIcon />
            )}
            Re-run AI descriptions
          </Button>
        </div>

        <ScrollArea className="min-h-0 flex-1">
          {isPreparing ? (
            <div className="flex h-64 flex-col items-center justify-center gap-2 text-sm text-muted-foreground">
              <LoaderCircleIcon className="size-6 animate-spin" />
              Reading columns and 50 sample rows…
            </div>
          ) : prepare.isError ? (
            <div className="flex h-64 flex-col items-center justify-center gap-3 px-6 text-center">
              <p className="text-sm text-destructive">
                Could not prepare columns for this file.
              </p>
              <Button type="button" variant="outline" onClick={handleReProfile}>
                Try again
              </Button>
            </div>
          ) : (
            <ul className="flex flex-col gap-3 p-4">
              {columns.map((column) => (
                <li
                  key={`${column.position}-${column.original_name}`}
                  className={
                    column.is_ignored
                      ? "rounded-lg border border-dashed border-border/80 bg-muted/40 p-3 opacity-80"
                      : "rounded-lg border border-border p-3"
                  }
                >
                  <div className="mb-2 flex flex-wrap items-center gap-2">
                    <span className="font-medium text-foreground">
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

                  <div className="grid gap-3 sm:grid-cols-2">
                    <div className="space-y-1.5">
                      <Label htmlFor={`display-${column.position}`}>
                        Display name
                      </Label>
                      <Input
                        id={`display-${column.position}`}
                        value={column.display_name}
                        onChange={(event) =>
                          updateColumn(column.position, {
                            display_name: event.target.value,
                          })
                        }
                      />
                    </div>
                    <div className="flex items-end gap-2 pb-1">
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

                  <div className="mt-3 space-y-1.5">
                    <Label htmlFor={`desc-${column.position}`}>
                      Description
                    </Label>
                    <Textarea
                      id={`desc-${column.position}`}
                      value={column.description || ""}
                      rows={2}
                      placeholder="What this column means…"
                      onChange={(event) =>
                        updateColumn(column.position, {
                          description: event.target.value || null,
                        })
                      }
                    />
                  </div>

                  {column.is_ignored ? (
                    <div className="mt-3 space-y-1.5">
                      <Label htmlFor={`reason-${column.position}`}>
                        Ignore reason
                      </Label>
                      <Input
                        id={`reason-${column.position}`}
                        value={column.ignore_reason || ""}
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
        </ScrollArea>

        <SheetFooter className="border-t sm:flex-row sm:justify-between">
          <p className="text-xs text-muted-foreground">
            Analysis uses only non-ignored columns and their descriptions.
          </p>
          <div className="flex gap-2">
            <Button
              type="button"
              variant="outline"
              onClick={() => onOpenChange(false)}
            >
              Cancel
            </Button>
            <Button
              type="button"
              disabled={!canSave || isPreparing}
              onClick={handleSave}
            >
              {save.isPending ? (
                <LoaderCircleIcon className="animate-spin" />
              ) : null}
              Save & continue
            </Button>
          </div>
        </SheetFooter>
      </SheetContent>
    </Sheet>
  )
}
