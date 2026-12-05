"use client"

import { ArrowRightIcon } from "lucide-react"

import { FadeUp } from "@/features/marketing/components/marketing-motion"

/** One vivid before → after moment for the landing narrative. */
export function BeforeAfterStrip() {
  return (
    <section
      aria-labelledby="before-after-heading"
      className="border-y border-border/60 bg-muted/20"
    >
      <div className="mx-auto w-full max-w-5xl px-4 py-14 sm:px-6">
        <FadeUp className="flex flex-col gap-2">
          <h2
            id="before-after-heading"
            className="text-sm font-medium tracking-wide text-primary uppercase"
          >
            From files to a shareable answer
          </h2>
          <p className="max-w-xl text-2xl font-semibold tracking-tight text-balance sm:text-3xl">
            Skip the spreadsheet dig and the PDF scavenger hunt.
          </p>
        </FadeUp>

        <div className="mt-10 grid items-stretch gap-4 md:grid-cols-[1fr_auto_1fr] md:gap-6">
          <FadeUp
            delay={0.06}
            className="flex flex-col gap-3 rounded-2xl border border-border/70 bg-card p-5"
          >
            <p className="text-xs font-medium tracking-wide text-muted-foreground uppercase">
              Before
            </p>
            <ul className="flex flex-col gap-2 text-sm leading-relaxed text-muted-foreground">
              <li>Tabs of revenue CSVs and conflicting totals</li>
              <li>Annual report PDFs with buried footnotes</li>
              <li>Another detour into SQL or pivot tables</li>
            </ul>
          </FadeUp>

          <FadeUp
            delay={0.1}
            className="hidden items-center justify-center text-muted-foreground md:flex"
            aria-hidden
          >
            <ArrowRightIcon className="size-5" />
          </FadeUp>

          <FadeUp
            delay={0.14}
            className="flex flex-col gap-3 rounded-2xl border border-primary/30 bg-card p-5"
          >
            <p className="text-xs font-medium tracking-wide text-primary uppercase">
              After
            </p>
            <ul className="flex flex-col gap-2 text-sm leading-relaxed text-foreground">
              <li>North America led Q4 at $1.42M (+18%)</li>
              <li>Bar chart pinned to “Q4 Review”</li>
              <li>Ready to export for the team meeting</li>
            </ul>
          </FadeUp>
        </div>
      </div>
    </section>
  )
}
