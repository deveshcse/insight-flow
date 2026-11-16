import Link from "next/link"

import { Button } from "@/components/ui/button"
import { siteConfig } from "@/config/site"

export default function HomePage() {
  return (
    <div className="flex min-h-svh flex-col items-center justify-center gap-6 p-6">
      <div className="flex max-w-md flex-col gap-3 text-center">
        <h1 className="text-3xl font-semibold tracking-tight">
          {siteConfig.name}
        </h1>
        <p className="text-muted-foreground">{siteConfig.description}</p>
      </div>
      <div className="flex gap-3">
        <Button asChild>
          <Link href="/login">Login</Link>
        </Button>
        <Button asChild variant="outline">
          <Link href="/register">Sign up</Link>
        </Button>
      </div>
    </div>
  )
}
