"use client"

import Link from "next/link"
import { DatabaseIcon, Trash2Icon } from "lucide-react"

import { Button } from "@/components/ui/button"
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table"
import { DataSourceLastTestBadge } from "@/features/data-sources/components/data-source-last-test-badge"
import type { DataSource } from "@/features/data-sources/types"

type DataSourcesTableProps = {
  sources: DataSource[]
  deleteDisabled: boolean
  onDelete: (source: DataSource) => void
}

function DeleteSourceButton({
  name,
  disabled,
  onDelete,
}: {
  name: string
  disabled: boolean
  onDelete: () => void
}) {
  return (
    <Button
      type="button"
      variant="ghost"
      size="icon"
      className="shrink-0 text-destructive hover:text-destructive"
      aria-label={`Delete ${name}`}
      disabled={disabled}
      onClick={onDelete}
    >
      <Trash2Icon />
    </Button>
  )
}

export function DataSourcesTable({
  sources,
  deleteDisabled,
  onDelete,
}: DataSourcesTableProps) {
  return (
    <>
      <ul className="grid gap-3 md:hidden">
        {sources.map((source) => (
          <li
            key={source.id}
            className="flex min-w-0 items-start gap-2 rounded-xl border border-border/60 px-3 py-3"
          >
            <Link
              href={`/app/data-sources/${source.id}`}
              className="min-w-0 flex-1 space-y-1 hover:opacity-80"
            >
              <p className="flex min-w-0 items-center gap-2 font-medium">
                <DatabaseIcon className="size-4 shrink-0 text-muted-foreground" />
                <span className="truncate">{source.name}</span>
              </p>
              <p className="truncate text-xs text-muted-foreground">
                {source.host}:{source.port} · {source.database_name}
              </p>
              <DataSourceLastTestBadge
                lastTestedAt={source.last_tested_at}
                lastTestOk={source.last_test_ok}
              />
            </Link>
            <DeleteSourceButton
              name={source.name}
              disabled={deleteDisabled}
              onDelete={() => onDelete(source)}
            />
          </li>
        ))}
      </ul>

      <div className="hidden min-w-0 md:block">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Name</TableHead>
              <TableHead>Host</TableHead>
              <TableHead>Database</TableHead>
              <TableHead>User</TableHead>
              <TableHead>Last test</TableHead>
              <TableHead>
                <span className="sr-only">Actions</span>
              </TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {sources.map((source) => (
              <TableRow key={source.id}>
                <TableCell className="max-w-48 font-medium">
                  <Link
                    href={`/app/data-sources/${source.id}`}
                    className="inline-flex max-w-full items-center gap-2 hover:opacity-80"
                  >
                    <DatabaseIcon className="size-4 shrink-0 text-muted-foreground" />
                    <span className="truncate">{source.name}</span>
                  </Link>
                </TableCell>
                <TableCell className="max-w-40 truncate text-muted-foreground">
                  {source.host}:{source.port}
                </TableCell>
                <TableCell className="max-w-32 truncate text-muted-foreground">
                  {source.database_name}
                </TableCell>
                <TableCell className="max-w-28 truncate text-muted-foreground">
                  {source.username}
                </TableCell>
                <TableCell>
                  <DataSourceLastTestBadge
                    lastTestedAt={source.last_tested_at}
                    lastTestOk={source.last_test_ok}
                  />
                </TableCell>
                <TableCell className="text-right">
                  <DeleteSourceButton
                    name={source.name}
                    disabled={deleteDisabled}
                    onDelete={() => onDelete(source)}
                  />
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </div>
    </>
  )
}
