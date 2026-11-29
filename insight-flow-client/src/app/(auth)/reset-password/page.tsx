import { RedirectIfAuthenticated } from "@/features/auth/components/redirect-if-authenticated"
import { ResetPasswordForm } from "@/features/auth/components/reset-password-form"

function firstParam(value: string | string[] | undefined) {
  if (Array.isArray(value)) return value[0] ?? null
  return value ?? null
}

export default async function ResetPasswordPage({
  searchParams,
}: {
  searchParams: Promise<{ token?: string | string[] }>
}) {
  const params = await searchParams
  const token = firstParam(params.token)

  return (
    <div className="flex min-h-svh w-full items-center justify-center p-6 md:p-10">
      <RedirectIfAuthenticated redirectTo="/app">
        <div className="w-full max-w-sm">
          <ResetPasswordForm token={token} />
        </div>
      </RedirectIfAuthenticated>
    </div>
  )
}
