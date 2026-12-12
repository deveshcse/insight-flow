"use client"

import { useEffect } from "react"
import { useForm } from "react-hook-form"
import { zodResolver } from "@hookform/resolvers/zod"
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
import { useCreateDataSource } from "@/features/data-sources/hooks/use-data-sources"
import {
  connectDataSourceSchema,
  type ConnectDataSourceInput,
} from "@/features/data-sources/schemas"

const DEFAULTS: ConnectDataSourceInput = {
  name: "",
  host: "localhost",
  port: 5432,
  database_name: "",
  username: "",
  password: "",
  ssl_mode: "prefer",
}

const FORM_ID = "connect-data-source-form"

type ConnectDataSourceDialogProps = {
  open: boolean
  onOpenChange: (open: boolean) => void
}

export function ConnectDataSourceDialog({
  open,
  onOpenChange,
}: ConnectDataSourceDialogProps) {
  const createSource = useCreateDataSource()
  const form = useForm<ConnectDataSourceInput>({
    resolver: zodResolver(connectDataSourceSchema),
    defaultValues: DEFAULTS,
  })

  useEffect(() => {
    if (open) form.reset(DEFAULTS)
  }, [open, form])

  const handleOpenChange = (next: boolean) => {
    if (createSource.isPending) return
    onOpenChange(next)
  }

  const onSubmit = form.handleSubmit((values) => {
    createSource.mutate(
      {
        ...values,
        ssl_mode: values.ssl_mode.trim() || "prefer",
        engine: "postgres",
      },
      {
        onSuccess: () => {
          toast.success("Data source connected")
          form.reset(DEFAULTS)
          onOpenChange(false)
        },
        onError: () => toast.error("Could not create data source"),
      }
    )
  })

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

        <DialogFooter className="shrink-0">
          <Button
            type="button"
            variant="outline"
            disabled={createSource.isPending}
            onClick={() => handleOpenChange(false)}
          >
            Cancel
          </Button>
          <Button
            type="submit"
            form={FORM_ID}
            disabled={createSource.isPending}
          >
            {createSource.isPending ? "Saving…" : "Connect"}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
