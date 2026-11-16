import Link from "next/link"

import { Button } from "@/components/ui/button"

export default function NotFound() {
  return (
    <div className="flex min-h-svh flex-col items-center justify-center gap-4 p-6">
      <h2 className="text-lg font-medium">Page not found</h2>
      <Button asChild>
        <Link href="/">Go home</Link>
      </Button>
    </div>
  )
}
