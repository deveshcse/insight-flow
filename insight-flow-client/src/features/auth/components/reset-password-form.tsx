"use client"

import Link from "next/link"
import { useForm } from "react-hook-form"
import { zodResolver } from "@hookform/resolvers/zod"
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
  FieldError,
  FieldGroup,
  FieldLabel,
} from "@/components/ui/field"
import { Input } from "@/components/ui/input"
import { useResetPassword } from "@/features/auth/hooks/use-auth-mutations"
import {
  resetPasswordSchema,
  type ResetPasswordInput,
} from "@/features/auth/schemas"

type ResetPasswordFormProps = {
  className?: string
  token: string | null
}

export function ResetPasswordForm({ className, token }: ResetPasswordFormProps) {
  const resetPassword = useResetPassword()
  const form = useForm<ResetPasswordInput>({
    resolver: zodResolver(resetPasswordSchema),
    defaultValues: { password: "", confirm_password: "" },
  })

  const onSubmit = form.handleSubmit((values) => {
    if (!token) {
      toast.error("Missing reset token. Request a new password reset link.")
      return
    }
    resetPassword.mutate({ token, password: values.password })
  })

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
                <Field data-invalid={Boolean(form.formState.errors.password)}>
                  <FieldLabel htmlFor="password">New password</FieldLabel>
                  <Input
                    id="password"
                    type="password"
                    autoComplete="new-password"
                    aria-invalid={Boolean(form.formState.errors.password)}
                    {...form.register("password")}
                  />
                  <FieldDescription>
                    Must be at least 8 characters long.
                  </FieldDescription>
                  <FieldError errors={[form.formState.errors.password]} />
                </Field>
                <Field
                  data-invalid={Boolean(form.formState.errors.confirm_password)}
                >
                  <FieldLabel htmlFor="confirm_password">
                    Confirm password
                  </FieldLabel>
                  <Input
                    id="confirm_password"
                    type="password"
                    autoComplete="new-password"
                    aria-invalid={Boolean(
                      form.formState.errors.confirm_password
                    )}
                    {...form.register("confirm_password")}
                  />
                  <FieldError
                    errors={[form.formState.errors.confirm_password]}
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
