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

export function DataSourcesTable({
  sources,
  deleteDisabled,
  onDelete,
}: DataSourcesTableProps) {
  return (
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
            <TableCell className="font-medium">
              <Link
                href={`/app/data-sources/${source.id}`}
                className="inline-flex items-center gap-2 hover:opacity-80"
              >
                <DatabaseIcon className="size-4 shrink-0 text-muted-foreground" />
                {source.name}
              </Link>
            </TableCell>
            <TableCell className="text-muted-foreground">
              {source.host}:{source.port}
            </TableCell>
            <TableCell className="text-muted-foreground">
              {source.database_name}
            </TableCell>
            <TableCell className="text-muted-foreground">
              {source.username}
            </TableCell>
            <TableCell>
              <DataSourceLastTestBadge
                lastTestedAt={source.last_tested_at}
                lastTestOk={source.last_test_ok}
              />
            </TableCell>
            <TableCell className="text-right">
              <Button
                type="button"
                variant="ghost"
                size="icon"
                className="text-destructive hover:text-destructive"
                aria-label={`Delete ${source.name}`}
                disabled={deleteDisabled}
                onClick={() => onDelete(source)}
              >
                <Trash2Icon />
              </Button>
            </TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  )
}
