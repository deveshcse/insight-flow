"use client"

import { useRouter } from "next/navigation"
import { CompassIcon } from "lucide-react"

import { Button } from "@/components/ui/button"
import { useProductTourStore } from "@/features/product-tour/store"

/** Settings control to re-run the dashboard product tour. */
export function ReplayTourCard() {
  const router = useRouter()
  const start = useProductTourStore((s) => s.start)

  return (
    <section className="space-y-3">
      <h2 className="text-sm font-medium">Product tour</h2>
      <div className="border-border flex flex-col gap-3 rounded-xl border p-4 sm:flex-row sm:items-center sm:justify-between">
        <div className="space-y-1">
          <p className="text-sm font-medium">Replay walkthrough</p>
          <p className="text-muted-foreground text-xs leading-relaxed">
            Spotlight the attach → prepare → ask → report path again.
          </p>
        </div>
        <Button
          type="button"
          variant="outline"
          size="sm"
          className="shrink-0 gap-1.5"
          onClick={() => {
            router.push("/app")
            start()
          }}
        >
          <CompassIcon className="size-3.5" />
          Start tour
        </Button>
      </div>
    </section>
  )
}
