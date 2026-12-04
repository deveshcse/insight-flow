import { siteConfig } from "@/config/site"
import { HeroDemo } from "@/features/marketing/components/hero-demo"
import { MarketingHeroCtas } from "@/features/marketing/components/marketing-hero-ctas"
import {
  HeroReveal,
  MarketingMotionProvider,
} from "@/features/marketing/components/marketing-motion"
import { OnboardingSteps } from "@/features/marketing/components/onboarding-steps"
import { ProductCapabilities } from "@/features/marketing/components/product-capabilities"

export default function HomePage() {
  return (
    <MarketingMotionProvider>
      <section className="marketing-hero relative overflow-hidden">
        <div
          className="pointer-events-none absolute inset-0 marketing-hero-glow"
          aria-hidden
        />
        <div className="relative mx-auto grid w-full max-w-5xl gap-10 px-4 py-16 sm:px-6 sm:py-20 lg:grid-cols-[0.95fr_1.05fr] lg:items-center lg:gap-12 lg:py-24">
          <div className="flex flex-col gap-6">
            <HeroReveal delay={0}>
              <p className="text-sm font-medium tracking-wide text-primary">
                {siteConfig.name}
              </p>
            </HeroReveal>
            <HeroReveal delay={0.06}>
              <h1 className="text-4xl font-semibold tracking-tight text-balance sm:text-5xl">
                Ask CSVs and PDFs. Watch agents deliver answers.
              </h1>
            </HeroReveal>
            <HeroReveal delay={0.12}>
              <p className="max-w-md text-base leading-relaxed text-muted-foreground text-pretty sm:text-lg">
                Multi-agent analysis for tabular data, RAG for native PDFs, live
                steps in chat, charts you can pin to reports—and your own LLM keys
                when you want them.
              </p>
            </HeroReveal>
            <HeroReveal delay={0.18} className="flex flex-wrap gap-3">
              <MarketingHeroCtas />
            </HeroReveal>
          </div>
          <HeroReveal delay={0.14}>
            <HeroDemo />
          </HeroReveal>
        </div>
      </section>
      <OnboardingSteps />
      <ProductCapabilities />
    </MarketingMotionProvider>
  )
}
