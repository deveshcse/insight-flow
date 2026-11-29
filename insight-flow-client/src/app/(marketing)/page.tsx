import { siteConfig } from "@/config/site"
import { HeroCharts } from "@/features/marketing/components/hero-charts"
import { MarketingHeroCtas } from "@/features/marketing/components/marketing-hero-ctas"
import { OnboardingSteps } from "@/features/marketing/components/onboarding-steps"
import { ProductCapabilities } from "@/features/marketing/components/product-capabilities"

export default function HomePage() {
  return (
    <>
      <section className="marketing-hero relative overflow-hidden">
        <div
          className="pointer-events-none absolute inset-0 marketing-hero-glow"
          aria-hidden
        />
        <div className="relative mx-auto grid w-full max-w-5xl gap-10 px-4 py-16 sm:px-6 sm:py-20 lg:grid-cols-[1.05fr_0.95fr] lg:items-center lg:gap-12 lg:py-24">
          <div className="flex flex-col gap-6">
            <p className="text-sm font-medium tracking-wide text-primary">
              {siteConfig.name}
            </p>
            <h1 className="text-4xl font-semibold tracking-tight text-balance sm:text-5xl">
              Ask CSVs and PDFs. Watch agents deliver answers.
            </h1>
            <p className="max-w-md text-base leading-relaxed text-muted-foreground text-pretty sm:text-lg">
              Multi-agent analysis for tabular data, RAG for native PDFs, live
              steps in chat, charts you can pin to reports—and your own LLM keys
              when you want them.
            </p>
            <div className="flex flex-wrap gap-3">
              <MarketingHeroCtas />
            </div>
          </div>
          <HeroCharts />
        </div>
      </section>
      <OnboardingSteps />
      <ProductCapabilities />
    </>
  )
}
