"use client"

import Link from "next/link"
import { toast } from "sonner"
import { cn } from "cn"

import { Button } from "@/components/ui/button"
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card"
import {
  Field,
  FieldDescription,
  FieldGroup,
  FieldLabel,
} from "@/components/ui/field"
import { Input } from "@/components/ui/input"
import { useResetPassword } from "@/features/auth/hooks/use-auth-mutations"

type ResetPasswordFormProps = {
  className?: string
  token: string | null
}

export function ResetPasswordForm({ className, token }: ResetPasswordFormProps) {
  const resetPassword = useResetPassword()

  function onSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!token) {
      toast.error("Missing reset token. Request a new password reset link.")
      return
    }

    const formData = new FormData(event.currentTarget)
    const password = String(formData.get("password") ?? "")
    const confirmPassword = String(formData.get("confirm_password") ?? "")

    if (password !== confirmPassword) {
      toast.error("Passwords do not match")
      return
    }

    resetPassword.mutate({ token, password })
  }

  return (
    <div className={cn("flex flex-col gap-6", className)}>
      <Card>
        <CardHeader>
          <CardTitle>Reset your password</CardTitle>
          <CardDescription>
            Choose a new password for your account.
          </CardDescription>
        </CardHeader>
        <CardContent>
          {!token ? (
            <FieldGroup>
              <FieldDescription>
                This reset link is missing or invalid. Request a new one to
                continue.
              </FieldDescription>
              <Field>
                <Button asChild>
                  <Link href="/forgot-password">Request new link</Link>
                </Button>
                <FieldDescription className="text-center">
                  Or <Link href="/login">return to login</Link>
                </FieldDescription>
              </Field>
            </FieldGroup>
          ) : (
            <form onSubmit={onSubmit}>
              <FieldGroup>
                <Field>
                  <FieldLabel htmlFor="password">New password</FieldLabel>
                  <Input
                    id="password"
                    name="password"
                    type="password"
                    autoComplete="new-password"
                    minLength={8}
                    required
                  />
                  <FieldDescription>
                    Must be at least 8 characters long.
                  </FieldDescription>
                </Field>
                <Field>
                  <FieldLabel htmlFor="confirm_password">
                    Confirm password
                  </FieldLabel>
                  <Input
                    id="confirm_password"
                    name="confirm_password"
                    type="password"
                    autoComplete="new-password"
                    minLength={8}
                    required
                  />
                </Field>
                <Field>
                  <Button type="submit" disabled={resetPassword.isPending}>
                    {resetPassword.isPending
                      ? "Updating password..."
                      : "Update password"}
                  </Button>
                  <FieldDescription className="text-center">
                    <Link href="/login">Back to login</Link>
                  </FieldDescription>
                </Field>
              </FieldGroup>
            </form>
          )}
        </CardContent>
      </Card>
    </div>
  )
}
