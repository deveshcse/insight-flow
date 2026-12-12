"use client"

import { toast } from "sonner"

import { Button } from "@/components/ui/button"
import { useTestDataSource } from "@/features/data-sources/hooks/use-data-sources"
import type { DataSource } from "@/features/data-sources/types"

type DataSourceConnectionSectionProps = {
  source: DataSource
}

export function DataSourceConnectionSection({
  source,
}: DataSourceConnectionSectionProps) {
  const testSource = useTestDataSource(source.id)

  return (
    <section className="grid gap-6">
      <div>
        <h2 className="text-lg font-medium">Connection</h2>
        <p className="mt-1 text-sm text-muted-foreground">
          Verify reachability. Passwords stay encrypted and are never shown.
        </p>
      </div>

      <dl className="grid gap-3 text-sm sm:grid-cols-2">
        <div>
          <dt className="text-muted-foreground">Host</dt>
          <dd className="font-medium">
            {source.host}:{source.port}
          </dd>
        </div>
        <div>
          <dt className="text-muted-foreground">Database</dt>
          <dd className="font-medium">{source.database_name}</dd>
        </div>
        <div>
          <dt className="text-muted-foreground">Username</dt>
          <dd className="font-medium">{source.username}</dd>
        </div>
        <div>
          <dt className="text-muted-foreground">SSL mode</dt>
          <dd className="font-medium">{source.ssl_mode}</dd>
        </div>
        <div className="sm:col-span-2">
          <dt className="text-muted-foreground">Last test</dt>
          <dd className="font-medium">
            {source.last_tested_at
              ? `${source.last_test_ok ? "OK" : "Failed"} · ${new Date(
                  source.last_tested_at
                ).toLocaleString()}`
              : "Not tested yet"}
          </dd>
        </div>
      </dl>

      <div>
        <Button
          type="button"
          size="sm"
          variant="outline"
          disabled={testSource.isPending}
          onClick={() =>
            testSource.mutate(undefined, {
              onSuccess: (result) =>
                toast[result.ok ? "success" : "error"](
                  result.ok
                    ? `Connected · ${result.server_version || "ok"}`
                    : result.detail || "Connection failed"
                ),
            })
          }
        >
          {testSource.isPending ? "Testing…" : "Test connection"}
        </Button>
      </div>
    </section>
  )
}
