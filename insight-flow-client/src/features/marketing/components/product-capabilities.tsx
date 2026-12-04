"use client"

import {
  ActivityIcon,
  CheckCircle2Icon,
  FileTextIcon,
  KeyRoundIcon,
  SparklesIcon,
  WorkflowIcon,
} from "lucide-react"

import { ChartBody } from "@/features/analysis/components/analysis-chart-body"
import type { ChartSpec } from "@/features/analysis/types"
import { FadeUp } from "@/features/marketing/components/marketing-motion"

const PIPELINE_STEPS = [
  "Discovery",
  "Planner",
  "Approval",
  "Sandbox",
  "Critic",
  "Answer",
] as const

const PROVIDERS = ["Google Gemini", "OpenAI", "Anthropic", "Server default"] as const

const BENTO_CHART_SPEC: ChartSpec = {
  type: "area",
  title: "Weekly Active Insights",
  x_key: "week",
  y_keys: ["queries"],
  data: [
    { week: "W1", queries: 180 },
    { week: "W2", queries: 260 },
    { week: "W3", queries: 340 },
    { week: "W4", queries: 490 },
    { week: "W5", queries: 610 },
  ],
}

export function ProductCapabilities() {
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
            What you get
          </h2>
          <p className="max-w-xl text-2xl font-semibold tracking-tight text-balance sm:text-3xl">
            Built for real tabular data, native PDFs, and transparent agent runs.
          </p>
        </FadeUp>

        <div className="mt-10 grid grid-cols-1 gap-4 md:grid-cols-6">
          {/* Tile 1: CSV Agent Pipeline */}
          <FadeUp
            delay={0.04}
            className="flex flex-col justify-between gap-6 rounded-2xl border border-border/70 bg-card p-6 transition-colors duration-200 hover:border-primary/40 md:col-span-4"
          >
            <div className="flex flex-col gap-2">
              <div className="inline-flex w-fit items-center gap-2 rounded-full bg-primary/10 px-2.5 py-1 text-xs font-medium text-primary">
                <WorkflowIcon className="size-3.5" />
                CSV agent pipeline
              </div>
              <h3 className="text-lg font-semibold tracking-tight">
                Structured multi-agent execution from schema to verified answer
              </h3>
              <p className="text-sm leading-relaxed text-muted-foreground">
                Discovery, planning, human approval when needed, sandboxed pandas
                execution, critic verification, and a synthesized response.
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              {PIPELINE_STEPS.map((step, index) => (
                <div key={step} className="flex items-center gap-2">
                  <span className="inline-flex items-center gap-1.5 rounded-lg border border-border/80 bg-muted/50 px-2.5 py-1 text-xs font-medium text-foreground">
                    <CheckCircle2Icon className="size-3.5 text-primary" />
                    {step}
                  </span>
                  {index < PIPELINE_STEPS.length - 1 && (
                    <span className="text-xs text-muted-foreground/60">→</span>
                  )}
                </div>
              ))}
            </div>
          </FadeUp>

          {/* Tile 2: Your models (BYOK) */}
          <FadeUp
            delay={0.08}
            className="flex flex-col justify-between gap-5 rounded-2xl border border-border/70 bg-card p-6 transition-colors duration-200 hover:border-primary/40 md:col-span-2"
          >
            <div className="flex flex-col gap-2">
              <div className="inline-flex w-fit items-center gap-2 rounded-full bg-primary/10 px-2.5 py-1 text-xs font-medium text-primary">
                <KeyRoundIcon className="size-3.5" />
                Your models
              </div>
              <h3 className="text-lg font-semibold tracking-tight">
                Bring your own keys
              </h3>
              <p className="text-sm leading-relaxed text-muted-foreground">
                Start with server defaults or connect your own provider keys.
              </p>
            </div>
            <div className="flex flex-wrap gap-2">
              {PROVIDERS.map((provider) => (
                <span
                  key={provider}
                  className="rounded-md border border-border/80 bg-muted/40 px-2.5 py-1 text-xs font-medium text-foreground"
                >
                  {provider}
                </span>
              ))}
            </div>
          </FadeUp>

          {/* Tile 3: PDF Q&A */}
          <FadeUp
            delay={0.12}
            className="flex flex-col justify-between gap-5 rounded-2xl border border-border/70 bg-card p-6 transition-colors duration-200 hover:border-primary/40 md:col-span-2"
          >
            <div className="flex flex-col gap-2">
              <div className="inline-flex w-fit items-center gap-2 rounded-full bg-primary/10 px-2.5 py-1 text-xs font-medium text-primary">
                <FileTextIcon className="size-3.5" />
                PDF Q&amp;A
              </div>
              <h3 className="text-lg font-semibold tracking-tight">
                Grounded native PDF retrieval
              </h3>
              <p className="text-sm leading-relaxed text-muted-foreground">
                Indexed markdown chunks with page-level citations over your
                documents.
              </p>
            </div>
            <div className="grid gap-2 rounded-xl border border-border/70 bg-muted/40 p-3 text-xs">
              <div className="flex items-center justify-between font-medium text-foreground">
                <span>annual_report_2026.pdf</span>
                <span className="rounded bg-primary/10 px-1.5 py-0.5 text-[10px] text-primary">
                  p. 14, 22
                </span>
              </div>
              <p className="text-muted-foreground">
                “Operating margin expanded 210 bps YoY driven by enterprise renewals.”
              </p>
            </div>
          </FadeUp>

          {/* Tile 4: Charts & Reports (uses real ChartBody) */}
          <FadeUp
            delay={0.16}
            className="flex flex-col justify-between gap-4 rounded-2xl border border-border/70 bg-card p-6 transition-colors duration-200 hover:border-primary/40 md:col-span-4"
          >
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div className="flex flex-col gap-1.5">
                <div className="inline-flex w-fit items-center gap-2 rounded-full bg-primary/10 px-2.5 py-1 text-xs font-medium text-primary">
                  <SparklesIcon className="size-3.5" />
                  Charts &amp; reports
                </div>
                <h3 className="text-lg font-semibold tracking-tight">
                  Interactive charts you can pin and export
                </h3>
              </div>
              <span className="rounded-lg border border-border/80 bg-muted/50 px-2.5 py-1 text-xs font-medium text-foreground">
                Export PDF / Markdown
              </span>
            </div>
            <div className="rounded-xl border border-border/60 bg-muted/20 p-3">
              <ChartBody chart={BENTO_CHART_SPEC} className="h-44" />
            </div>
          </FadeUp>

          {/* Tile 5: Live agent visibility */}
          <FadeUp
            delay={0.2}
            className="flex flex-col justify-between gap-4 rounded-2xl border border-border/70 bg-card p-6 transition-colors duration-200 hover:border-primary/40 md:col-span-3"
          >
            <div className="flex flex-col gap-2">
              <div className="inline-flex w-fit items-center gap-2 rounded-full bg-primary/10 px-2.5 py-1 text-xs font-medium text-primary">
                <ActivityIcon className="size-3.5" />
                Live agent visibility
              </div>
              <h3 className="text-lg font-semibold tracking-tight">
                Streamed steps right in chat
              </h3>
              <p className="text-sm leading-relaxed text-muted-foreground">
                Watch every node, tool call, and critic check stream live via AG-UI.
              </p>
            </div>
            <div className="flex items-center justify-between rounded-xl border border-border/70 bg-muted/40 px-3 py-2 font-mono text-xs text-muted-foreground">
              <span className="text-foreground">run_pandas_query</span>
              <span>0.42s · 1,240 rows</span>
            </div>
          </FadeUp>

          {/* Tile 6: Prep & quality */}
          <FadeUp
            delay={0.24}
            className="flex flex-col justify-between gap-4 rounded-2xl border border-border/70 bg-card p-6 transition-colors duration-200 hover:border-primary/40 md:col-span-3"
          >
            <div className="flex flex-col gap-2">
              <div className="inline-flex w-fit items-center gap-2 rounded-full bg-primary/10 px-2.5 py-1 text-xs font-medium text-primary">
                <CheckCircle2Icon className="size-3.5" />
                Prep &amp; quality
              </div>
              <h3 className="text-lg font-semibold tracking-tight">
                Cleaner frames before analysis
              </h3>
              <p className="text-sm leading-relaxed text-muted-foreground">
                Review columns, fix empty values, and normalize types before agents
                run.
              </p>
            </div>
            <div className="flex flex-wrap gap-2 text-xs">
              <span className="rounded-md bg-muted px-2.5 py-1 text-foreground">
                3 nulls filled
              </span>
              <span className="rounded-md bg-muted px-2.5 py-1 text-foreground">
                ISO dates normalized
              </span>
              <span className="rounded-md bg-primary/10 px-2.5 py-1 font-medium text-primary">
                Ready
              </span>
            </div>
          </FadeUp>
        </div>
      </div>
    </section>
  )
}
