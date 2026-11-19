"use client"

import { useEffect, useMemo, useState } from "react"

import {
  cloneColumns,
  countIgnoredRows,
  initialColumns,
  reviewSnapshot,
  withUserContext,
} from "@/features/documents/hooks/column-review-state"
import {
  usePrepareColumns,
  useSaveColumns,
} from "@/features/documents/hooks/use-documents"
import type {
  Document,
  DocumentColumn,
  DocumentProfile,
} from "@/features/documents/types"

export function useColumnReview(
  document: Document,
  onSaved: (document: Document) => void,
  onOpenChange: (open: boolean) => void
) {
  const prepare = usePrepareColumns()
  const save = useSaveColumns()
  const isConfigured = Boolean(document.columns_configured_at)
  const [columns, setColumns] = useState(() => initialColumns(document))
  const [profile, setProfile] = useState<DocumentProfile | null>(
    () => document.profile
  )
  const [userContext, setUserContext] = useState(
    () => document.profile?.user_context || ""
  )
  const [baseline, setBaseline] = useState(() =>
    reviewSnapshot(
      initialColumns(document),
      document.profile?.user_context || "",
      document.profile
    )
  )
  const [lastSaved, setLastSaved] = useState<Document | null>(
    isConfigured ? document : null
  )

  function persistColumns(
    nextColumns: DocumentColumn[],
    nextProfile: DocumentProfile | null,
    nextContext: string,
    { silent = false }: { silent?: boolean } = {}
  ) {
    const used = nextColumns.filter((c) => !c.is_ignored).length
    if (!nextColumns.length || used === 0) return

    save.mutate(
      {
        documentId: document.id,
        payload: {
          columns: nextColumns,
          profile: withUserContext(nextProfile, nextContext),
        },
        silent,
      },
      {
        onSuccess: (saved) => {
          setLastSaved(saved)
          setColumns(cloneColumns(saved.columns))
          setProfile(saved.profile)
          setUserContext(saved.profile?.user_context || "")
          setBaseline(
            reviewSnapshot(
              cloneColumns(saved.columns),
              saved.profile?.user_context || "",
              saved.profile
            )
          )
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
        const nextContext = result.profile.user_context || userContext
        setColumns(nextColumns)
        setProfile(result.profile)
        setUserContext(nextContext)
        persistColumns(nextColumns, result.profile, nextContext, {
          silent: true,
        })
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
  const ignoredRows = useMemo(() => countIgnoredRows(profile), [profile])
  const isPreparing = prepare.isPending && columns.length === 0
  const isDirty = reviewSnapshot(columns, userContext, profile) !== baseline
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
        const nextContext = result.profile.user_context || userContext
        const nextProfile = withUserContext(result.profile, nextContext)
        setColumns(nextColumns)
        setProfile(nextProfile)
        setUserContext(nextContext)
        persistColumns(nextColumns, nextProfile, nextContext, { silent: true })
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
            profile: withUserContext(profile, userContext),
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
    onSaved(lastSaved || document)
    onOpenChange(false)
  }

  function handleCancel() {
    if (lastSaved) onSaved(lastSaved)
    onOpenChange(false)
  }

  return {
    prepare,
    save,
    columns,
    profile,
    userContext,
    setUserContext,
    usedCount,
    ignoredCount,
    ignoredRows,
    isPreparing,
    canDone,
    lastSaved,
    updateColumn,
    handleReProfile,
    handleDone,
    handleCancel,
  }
}
