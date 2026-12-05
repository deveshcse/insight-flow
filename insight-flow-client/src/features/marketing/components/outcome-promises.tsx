"use client"

import { FadeUp } from "@/features/marketing/components/marketing-motion"

const OUTCOME_PROMISES = [
  {
    title: "Answers you can trust",
    description:
      "Numbers and quotes come from your CSVs and PDFs, with page citations when it matters.",
    howItHappens: "Upload → Ask",
  },
  {
    title: "Charts you can keep",
    description:
      "Pin the visuals that matter into a report as you go, instead of screenshotting chat.",
    howItHappens: "Ask → Keep",
  },
  {
    title: "Reports that travel",
    description:
      "Export what you built for the next meeting: answers and charts in one place.",
    howItHappens: "Keep → Share",
  },
] as const

/** Three outcome promises visitors leave with, not process steps. */
export function OutcomePromises() {
  return (
    <section
      aria-labelledby="outcomes-heading"
      className="mx-auto w-full max-w-5xl px-4 py-14 sm:px-6"
    >
      <FadeUp>
        <h2
          id="outcomes-heading"
          className="text-sm font-medium tracking-wide text-muted-foreground uppercase"
        >
          What you leave with
        </h2>
      </FadeUp>
      <ol className="mt-8 grid gap-8 sm:grid-cols-3 sm:gap-6">
        {OUTCOME_PROMISES.map((item, index) => (
          <li key={item.title}>
            <FadeUp delay={index * 0.08} className="flex flex-col gap-2">
              <h3 className="text-lg font-semibold tracking-tight">
                {item.title}
              </h3>
              <p className="text-sm leading-relaxed text-muted-foreground">
                {item.description}
              </p>
              <p className="text-xs text-muted-foreground/80">
                {item.howItHappens}
              </p>
            </FadeUp>
          </li>
        ))}
      </ol>
    </section>
  )
}
