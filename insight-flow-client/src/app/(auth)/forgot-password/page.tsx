import { ForgotPasswordForm } from "@/features/auth/components/forgot-password-form"
import { RedirectIfAuthenticated } from "@/features/auth/components/redirect-if-authenticated"

export default function ForgotPasswordPage() {
  return (
    <div className="flex min-h-svh w-full items-center justify-center p-6 md:p-10">
      <RedirectIfAuthenticated redirectTo="/app">
        <div className="w-full max-w-sm">
          <ForgotPasswordForm />
        </div>
      </RedirectIfAuthenticated>
    </div>
  )
}
