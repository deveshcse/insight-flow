import Link from "next/link"

import { SiteLogo } from "@/components/site-logo"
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
      <div className="flex w-full max-w-sm flex-col gap-6">
        <Link href="/" className="self-center">
          <SiteLogo />
        </Link>
        <RedirectIfAuthenticated redirectTo={redirectTo}>
          <RegisterForm redirectTo={redirectTo} />
        </RedirectIfAuthenticated>
      </div>
    </div>
  )
}
