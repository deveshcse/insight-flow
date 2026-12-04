"use client"

import { FadeUp } from "@/features/marketing/components/marketing-motion"

const ONBOARDING_STEPS = [
  {
    step: "01",
    title: "Upload",
    description: "Attach CSVs (multi-file OK) or a native PDF to a chat.",
  },
  {
    step: "02",
    title: "Ask",
    description:
      "Ask in plain language. Agents plan, run sandboxed analysis, or retrieve from your PDF—streamed live.",
  },
  {
    step: "03",
    title: "Keep",
    description:
      "Read the answer, inspect charts, and save visuals into reports you can export.",
  },
] as const

export function OnboardingSteps() {
  return (
    <section
      aria-labelledby="onboarding-heading"
      className="mx-auto w-full max-w-5xl px-4 py-14 sm:px-6"
    >
      <FadeUp>
        <h2
          id="onboarding-heading"
          className="text-sm font-medium tracking-wide text-muted-foreground uppercase"
        >
          How it works
        </h2>
      </FadeUp>
      <ol className="mt-8 grid gap-8 sm:grid-cols-3 sm:gap-6">
        {ONBOARDING_STEPS.map((item, index) => (
          <li key={item.step}>
            <FadeUp
              delay={index * 0.08}
              className="flex flex-col gap-2"
            >
              <span className="font-mono text-xs text-primary">{item.step}</span>
              <h3 className="text-lg font-semibold tracking-tight">
                {item.title}
              </h3>
              <p className="text-sm leading-relaxed text-muted-foreground">
                {item.description}
              </p>
            </FadeUp>
          </li>
        ))}
      </ol>
    </section>
  )
}
