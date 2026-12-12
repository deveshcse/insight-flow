"use client"

import { useEffect } from "react"
import { useRouter } from "next/navigation"
import { useForm } from "react-hook-form"
import { zodResolver } from "@hookform/resolvers/zod"
import { LoaderCircleIcon } from "lucide-react"
import { toast } from "sonner"

import { Button } from "@/components/ui/button"
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog"
import { ConnectDataSourceFields } from "@/features/data-sources/components/connect-data-source-fields"
import {
  useCreateDataSource,
  useProbeDataSourceConnection,
} from "@/features/data-sources/hooks/use-data-sources"
import {
  connectDataSourceSchema,
  type ConnectDataSourceInput,
} from "@/features/data-sources/schemas"
import { apiErrorMessage } from "@/lib/api-error-message"

const DEFAULTS: ConnectDataSourceInput = {
  name: "",
  host: "localhost",
  port: 5432,
  database_name: "",
  username: "",
  password: "",
  ssl_mode: "prefer",
}

const CONNECTION_FIELDS = [
  "host",
  "port",
  "database_name",
  "username",
  "password",
  "ssl_mode",
] as const satisfies ReadonlyArray<keyof ConnectDataSourceInput>

const FORM_ID = "connect-data-source-form"

type ConnectDataSourceDialogProps = {
  open: boolean
  onOpenChange: (open: boolean) => void
}

export function ConnectDataSourceDialog({
  open,
  onOpenChange,
}: ConnectDataSourceDialogProps) {
  const router = useRouter()
  const createSource = useCreateDataSource()
  const probeConnection = useProbeDataSourceConnection()
  const form = useForm<ConnectDataSourceInput>({
    resolver: zodResolver(connectDataSourceSchema),
    defaultValues: DEFAULTS,
  })
  const isBusy = createSource.isPending || probeConnection.isPending

  useEffect(() => {
    if (open) form.reset(DEFAULTS)
  }, [open, form])

  const handleOpenChange = (next: boolean) => {
    if (isBusy) return
    onOpenChange(next)
  }

  const onSubmit = form.handleSubmit((values) => {
    createSource.mutate(
      {
        ...values,
        engine: "postgres",
      },
      {
        onSuccess: (created) => {
          toast.success("Data source connected")
          form.reset(DEFAULTS)
          onOpenChange(false)
          router.push(`/app/data-sources/${created.id}`)
        },
        onError: (err) =>
          toast.error(apiErrorMessage(err, "Could not create data source")),
      }
    )
  })

  const onTestConnection = async () => {
    const isValid = await form.trigger([...CONNECTION_FIELDS])
    if (!isValid) return
    const values = form.getValues()
    probeConnection.mutate(
      {
        host: values.host,
        port: values.port,
        database_name: values.database_name,
        username: values.username,
        password: values.password,
        ssl_mode: values.ssl_mode,
        engine: "postgres",
      },
      {
        onSuccess: (result) =>
          toast[result.ok ? "success" : "error"](
            result.ok
              ? `Connected · ${result.server_version || "ok"}`
              : result.detail || "Connection failed"
          ),
        onError: (err) =>
          toast.error(apiErrorMessage(err, "Could not test connection")),
      }
    )
  }

  return (
    <Dialog open={open} onOpenChange={handleOpenChange}>
      <DialogContent className="flex max-h-[min(90dvh,44rem)] w-full flex-col gap-4 overflow-hidden sm:max-w-2xl">
        <DialogHeader className="shrink-0">
          <DialogTitle>Connect Postgres</DialogTitle>
          <DialogDescription>
            Save a read-only connection to use for scheduled reports.
          </DialogDescription>
        </DialogHeader>

        <form
          id={FORM_ID}
          onSubmit={onSubmit}
          className="min-h-0 flex-1 overflow-y-auto overscroll-contain pr-1"
        >
          <ConnectDataSourceFields form={form} />
        </form>

        <DialogFooter className="shrink-0 sm:justify-between">
          <Button
            type="button"
            variant="secondary"
            disabled={isBusy}
            onClick={() => void onTestConnection()}
          >
            {probeConnection.isPending ? (
              <LoaderCircleIcon className="animate-spin" />
            ) : null}
            {probeConnection.isPending ? "Testing…" : "Test connection"}
          </Button>
          <div className="flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
            <Button
              type="button"
              variant="outline"
              disabled={isBusy}
              onClick={() => handleOpenChange(false)}
            >
              Cancel
            </Button>
            <Button type="submit" form={FORM_ID} disabled={isBusy}>
              {createSource.isPending ? (
                <LoaderCircleIcon className="animate-spin" />
              ) : null}
              {createSource.isPending ? "Saving…" : "Connect"}
            </Button>
          </div>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
