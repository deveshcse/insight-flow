import { RedirectIfAuthenticated } from "@/features/auth/components/redirect-if-authenticated"
import { RegisterForm } from "@/features/auth/components/register-form"
import { getSafeRedirect } from "@/features/auth/lib/safe-redirect"

export default async function RegisterPage({
  searchParams,
}: {
  searchParams: Promise<{ next?: string | string[] }>
}) {
  const params = await searchParams
  const redirectTo = getSafeRedirect(params.next)

  return (
    <div className="flex min-h-svh w-full items-center justify-center p-6 md:p-10">
      <RedirectIfAuthenticated redirectTo={redirectTo} />
      <div className="w-full max-w-sm">
        <RegisterForm redirectTo={redirectTo} />
      </div>
    </div>
  )
}
