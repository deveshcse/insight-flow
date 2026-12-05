"use client"

import { FadeUp } from "@/features/marketing/components/marketing-motion"
import { ProductOutcomeTiles } from "@/features/marketing/components/product-outcome-tiles"

/** Outcome-oriented capabilities section for the marketing home page. */
export function ProductOutcomes() {
  return (
    <section
      aria-labelledby="capabilities-heading"
      className="border-t border-border/60 bg-muted/30"
    >
      <div className="mx-auto w-full max-w-5xl px-4 py-16 sm:px-6">
        <FadeUp className="flex flex-col gap-2">
          <h2
            id="capabilities-heading"
            className="text-sm font-medium tracking-wide text-primary uppercase"
          >
            Built for the job
          </h2>
          <p className="max-w-xl text-2xl font-semibold tracking-tight text-balance sm:text-3xl">
            Answers, citations, and reports, not a tour of the pipeline.
          </p>
        </FadeUp>
        <ProductOutcomeTiles />
      </div>
    </section>
  )
}
