const ONBOARDING_STEPS = [
  {
    step: "01",
    title: "Upload",
    description: "Add a CSV from your workspace.",
  },
  {
    step: "02",
    title: "Ask",
    description: "Ask in plain language—agents plan the analysis.",
  },
  {
    step: "03",
    title: "Insights",
    description: "Get a clear answer with charts you can keep.",
  },
] as const

export function OnboardingSteps() {
  return (
    <section
      aria-labelledby="onboarding-heading"
      className="mx-auto w-full max-w-5xl px-4 py-14 sm:px-6"
    >
      <h2
        id="onboarding-heading"
        className="text-sm font-medium tracking-wide text-muted-foreground uppercase"
      >
        How it works
      </h2>
      <ol className="mt-8 grid gap-8 sm:grid-cols-3 sm:gap-6">
        {ONBOARDING_STEPS.map((item) => (
          <li key={item.step} className="flex flex-col gap-2">
            <span className="font-mono text-xs text-primary">{item.step}</span>
            <h3 className="text-lg font-semibold tracking-tight">{item.title}</h3>
            <p className="text-sm leading-relaxed text-muted-foreground">
              {item.description}
            </p>
          </li>
        ))}
      </ol>
    </section>
  )
}
