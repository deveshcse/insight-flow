import Link from "next/link"

import { SiteLogo } from "@/components/site-logo"
import { LoginForm } from "@/features/auth/components/login-form"
import { RedirectIfAuthenticated } from "@/features/auth/components/redirect-if-authenticated"
import { getSafeRedirect } from "@/features/auth/lib/safe-redirect"

export default async function LoginPage({
  searchParams,
}: {
  searchParams: Promise<{ next?: string | string[] }>
}) {
  const params = await searchParams
  const redirectTo = getSafeRedirect(params.next)

  return (
    <div className="flex min-h-svh w-full items-center justify-center p-6 md:p-10">
      <RedirectIfAuthenticated redirectTo={redirectTo} />
      <div className="flex w-full max-w-sm flex-col gap-6">
        <Link href="/" className="self-center">
          <SiteLogo />
        </Link>
        <LoginForm redirectTo={redirectTo} />
      </div>
    </div>
  )
}
