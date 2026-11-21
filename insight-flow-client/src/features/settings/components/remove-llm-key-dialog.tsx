"use client"

import { LoaderCircleIcon } from "lucide-react"

import {
  AlertDialog,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "@/components/ui/alert-dialog"
import { Button } from "@/components/ui/button"

type RemoveLlmKeyDialogProps = {
  open: boolean
  providerLabel: string
  deleting: boolean
  onOpenChange: (open: boolean) => void
  onConfirm: () => void
}

export function RemoveLlmKeyDialog({
  open,
  providerLabel,
  deleting,
  onOpenChange,
  onConfirm,
}: RemoveLlmKeyDialogProps) {
  return (
    <AlertDialog
      open={open}
      onOpenChange={(next) => {
        if (deleting) return
        onOpenChange(next)
      }}
    >
      <AlertDialogContent size="default">
        <AlertDialogHeader>
          <AlertDialogTitle>Remove {providerLabel} key?</AlertDialogTitle>
          <AlertDialogDescription>
            Chat will stop using this provider until you add a key again. Server
            env keys (if any) still apply as a fallback.
          </AlertDialogDescription>
        </AlertDialogHeader>
        <AlertDialogFooter>
          <AlertDialogCancel disabled={deleting}>Cancel</AlertDialogCancel>
          <Button
            type="button"
            variant="destructive"
            disabled={deleting}
            onClick={onConfirm}
          >
            {deleting ? (
              <LoaderCircleIcon className="animate-spin" />
            ) : null}
            Remove key
          </Button>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  )
}
