"use client"

import Link from "next/link"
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
import { useLogout } from "@/features/auth/hooks/use-auth-mutations"
import { useSession } from "@/features/auth/hooks/use-session"
import { useUpdatePreferences } from "@/features/auth/hooks/use-update-preferences"
import { apiErrorMessage } from "@/lib/api-error-message"

/** Blocks the dashboard until the user accepts the current TERMS_VERSION. */
export function TermsAcceptanceGate() {
  const session = useSession()
  const updatePreferences = useUpdatePreferences()
  const logout = useLogout()
  const user = session.data
  const open = Boolean(user?.needs_terms_acceptance)

  return (
    <Dialog open={open}>
      <DialogContent showCloseButton={false} className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle>Updated Terms of Service</DialogTitle>
          <DialogDescription>
            We updated our terms (version {user?.terms_current_version ?? "—"}).
            Please review and accept to keep using InsightFlow, or reject to sign
            out.
          </DialogDescription>
        </DialogHeader>
        <p className="text-muted-foreground text-sm">
          Read the{" "}
          <Link href="/terms" className="text-foreground underline underline-offset-2">
            Terms of Service
          </Link>{" "}
          and{" "}
          <Link
            href="/privacy"
            className="text-foreground underline underline-offset-2"
          >
            Privacy Policy
          </Link>
          .
        </p>
        <DialogFooter className="gap-2 sm:justify-between">
          <Button
            type="button"
            variant="outline"
            disabled={updatePreferences.isPending || logout.isPending}
            onClick={() => {
              updatePreferences.mutate(
                { terms_action: "reject" },
                {
                  onSuccess: () => {
                    toast.message("You declined the updated terms")
                    logout.mutate()
                  },
                  onError: (error) => {
                    toast.error(apiErrorMessage(error, "Could not save choice"))
                  },
                }
              )
            }}
          >
            Reject
          </Button>
          <Button
            type="button"
            disabled={updatePreferences.isPending || logout.isPending}
            onClick={() => {
              updatePreferences.mutate(
                { terms_action: "accept" },
                {
                  onSuccess: () => toast.success("Terms accepted"),
                  onError: (error) => {
                    toast.error(apiErrorMessage(error, "Could not accept terms"))
                  },
                }
              )
            }}
          >
            Accept
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
