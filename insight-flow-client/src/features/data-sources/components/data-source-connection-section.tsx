"use client"

import { LoaderCircleIcon } from "lucide-react"
import { toast } from "sonner"

import { Button } from "@/components/ui/button"
import { DataSourceLastTestBadge } from "@/features/data-sources/components/data-source-last-test-badge"
import { useTestDataSource } from "@/features/data-sources/hooks/use-data-sources"
import type { DataSource } from "@/features/data-sources/types"
import { apiErrorMessage } from "@/lib/api-error-message"

type DataSourceConnectionSectionProps = {
  source: DataSource
}

export function DataSourceConnectionSection({
  source,
}: DataSourceConnectionSectionProps) {
  const testSource = useTestDataSource(source.id)

  return (
    <section className="grid min-w-0 gap-8 lg:grid-cols-[minmax(0,1fr)_16rem] lg:items-start lg:gap-12">
      <div className="grid min-w-0 gap-6">
        <div className="min-w-0">
          <h2 className="text-lg font-medium">Connection</h2>
          <p className="mt-1 max-w-xl text-sm text-muted-foreground">
            Verify reachability. Passwords stay encrypted and are never shown.
          </p>
        </div>

        <dl className="grid min-w-0 gap-x-8 gap-y-5 text-sm sm:grid-cols-2 xl:grid-cols-4">
          <div className="min-w-0">
            <dt className="text-muted-foreground">Host</dt>
            <dd className="mt-1 break-all font-medium">
              {source.host}:{source.port}
            </dd>
          </div>
          <div className="min-w-0">
            <dt className="text-muted-foreground">Database</dt>
            <dd className="mt-1 break-all font-medium">{source.database_name}</dd>
          </div>
          <div className="min-w-0">
            <dt className="text-muted-foreground">Username</dt>
            <dd className="mt-1 break-all font-medium">{source.username}</dd>
          </div>
          <div className="min-w-0">
            <dt className="text-muted-foreground">SSL mode</dt>
            <dd className="mt-1 break-all font-medium">{source.ssl_mode}</dd>
          </div>
          <div className="sm:col-span-2 xl:col-span-4">
            <dt className="text-muted-foreground">Last test</dt>
            <dd className="mt-2 flex flex-wrap items-center gap-2">
              <DataSourceLastTestBadge
                lastTestedAt={source.last_tested_at}
                lastTestOk={source.last_test_ok}
              />
              {source.last_tested_at ? (
                <span className="text-muted-foreground">
                  {new Date(source.last_tested_at).toLocaleString()}
                </span>
              ) : null}
            </dd>
          </div>
        </dl>
      </div>

      <div className="flex flex-col gap-3 lg:border-l lg:border-border/60 lg:pl-8">
        <p className="text-sm font-medium">Actions</p>
        <Button
          type="button"
          size="sm"
          variant="outline"
          className="w-fit"
          disabled={testSource.isPending}
          onClick={() =>
            testSource.mutate(undefined, {
              onSuccess: (result) =>
                toast[result.ok ? "success" : "error"](
                  result.ok
                    ? `Connected · ${result.server_version || "ok"}`
                    : result.detail || "Connection failed"
                ),
              onError: (err) =>
                toast.error(apiErrorMessage(err, "Could not test connection")),
            })
          }
        >
          {testSource.isPending ? (
            <LoaderCircleIcon className="animate-spin" />
          ) : null}
          {testSource.isPending ? "Testing…" : "Test connection"}
        </Button>
      </div>
    </section>
  )
}
