"use client"

import Link from "next/link"
import { useState } from "react"
import { useForm } from "react-hook-form"
import { zodResolver } from "@hookform/resolvers/zod"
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
import { useForgotPassword } from "@/features/auth/hooks/use-auth-mutations"
import {
  forgotPasswordSchema,
  type ForgotPasswordInput,
} from "@/features/auth/schemas"

type ForgotPasswordFormProps = {
  className?: string
}

export function ForgotPasswordForm({ className }: ForgotPasswordFormProps) {
  const forgotPassword = useForgotPassword()
  const [successMessage, setSuccessMessage] = useState<string | null>(null)
  const form = useForm<ForgotPasswordInput>({
    resolver: zodResolver(forgotPasswordSchema),
    defaultValues: { email: "" },
  })

  const onSubmit = form.handleSubmit((values) => {
    forgotPassword.mutate(
      { email: values.email },
      {
        onSuccess: (data) => {
          setSuccessMessage(data.message)
        },
      }
    )
  })

  return (
    <div className={cn("flex flex-col gap-6", className)}>
      <Card>
        <CardHeader>
          <CardTitle>Forgot your password?</CardTitle>
          <CardDescription>
            Enter your account email and we&apos;ll send a reset link.
          </CardDescription>
        </CardHeader>
        <CardContent>
          {successMessage ? (
            <FieldGroup>
              <FieldDescription>
                {successMessage} Check your inbox and spam folder.
              </FieldDescription>
              <Field>
                <Button asChild variant="outline">
                  <Link href="/login">Back to login</Link>
                </Button>
              </Field>
            </FieldGroup>
          ) : (
            <form onSubmit={onSubmit}>
              <FieldGroup>
                <Field data-invalid={Boolean(form.formState.errors.email)}>
                  <FieldLabel htmlFor="email">Email</FieldLabel>
                  <Input
                    id="email"
                    type="email"
                    placeholder="m@example.com"
                    autoComplete="email"
                    aria-invalid={Boolean(form.formState.errors.email)}
                    {...form.register("email")}
                  />
                  <FieldError errors={[form.formState.errors.email]} />
                </Field>
                <Field>
                  <Button type="submit" disabled={forgotPassword.isPending}>
                    {forgotPassword.isPending
                      ? "Sending link..."
                      : "Send reset link"}
                  </Button>
                  <FieldDescription className="text-center">
                    Remembered it? <Link href="/login">Sign in</Link>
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
