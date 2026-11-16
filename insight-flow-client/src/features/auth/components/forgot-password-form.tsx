"use client"

import Link from "next/link"
import { useState } from "react"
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
import { useForgotPassword } from "@/features/auth/hooks/use-auth-mutations"

type ForgotPasswordFormProps = {
  className?: string
}

export function ForgotPasswordForm({ className }: ForgotPasswordFormProps) {
  const forgotPassword = useForgotPassword()
  const [submitted, setSubmitted] = useState(false)

  function onSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const formData = new FormData(event.currentTarget)
    const email = String(formData.get("email") ?? "").trim()

    forgotPassword.mutate(
      { email },
      {
        onSuccess: () => {
          setSubmitted(true)
        },
      }
    )
  }

  return (
    <div className={cn("flex flex-col gap-6", className)}>
      <Card>
        <CardHeader>
          <CardTitle>Forgot your password?</CardTitle>
          <CardDescription>
            Enter your email and we&apos;ll send a reset link if an account
            exists.
          </CardDescription>
        </CardHeader>
        <CardContent>
          {submitted ? (
            <FieldGroup>
              <FieldDescription>
                If an account exists with that email, password reset
                instructions have been sent. Check your inbox and spam folder.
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
                <Field>
                  <FieldLabel htmlFor="email">Email</FieldLabel>
                  <Input
                    id="email"
                    name="email"
                    type="email"
                    placeholder="m@example.com"
                    autoComplete="email"
                    required
                  />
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
