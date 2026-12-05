"use client"

import {
  FileSpreadsheetIcon,
  FileTextIcon,
  KeyRoundIcon,
  SparklesIcon,
  TableIcon,
} from "lucide-react"

import { ChartBody } from "@/features/analysis/components/analysis-chart-body"
import type { ChartSpec } from "@/features/analysis/types"
import { FadeUp } from "@/features/marketing/components/marketing-motion"

const OUTCOME_CHART_SPEC: ChartSpec = {
  type: "area",
  title: "Insights saved to reports",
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

const TILE_SHELL =
  "flex flex-col justify-between gap-4 rounded-2xl border border-border/70 bg-card p-6 transition-colors duration-200 hover:border-primary/40"

/** Job-oriented landing tiles (answers, citations, charts, light trust). */
export function ProductOutcomeTiles() {
  return (
    <div className="mt-10 grid grid-cols-1 gap-4 md:grid-cols-6">
      <FadeUp delay={0.04} className={`${TILE_SHELL} md:col-span-4`}>
        <div className="flex flex-col gap-2">
          <div className="inline-flex w-fit items-center gap-2 rounded-full bg-primary/10 px-2.5 py-1 text-xs font-medium text-primary">
            <FileSpreadsheetIcon className="size-3.5" />
            Ask your data
          </div>
          <h3 className="text-lg font-semibold tracking-tight">
            Ask the questions you&apos;d ask an analyst
          </h3>
          <p className="text-sm leading-relaxed text-muted-foreground">
            Plain-language questions over your CSVs. Get numbers back without
            writing SQL or building another pivot.
          </p>
        </div>
        <div className="grid gap-2 rounded-xl border border-border/70 bg-muted/40 p-3 text-xs">
          <p className="font-medium text-foreground">
            “Which regions missed quota last quarter?”
          </p>
          <p className="text-muted-foreground">
            APAC missed by 6%; LATAM by 4%. NA and EMEA cleared targets.
          </p>
        </div>
      </FadeUp>

      <FadeUp delay={0.08} className={`${TILE_SHELL} md:col-span-2`}>
        <div className="flex flex-col gap-2">
          <div className="inline-flex w-fit items-center gap-2 rounded-full bg-primary/10 px-2.5 py-1 text-xs font-medium text-primary">
            <FileTextIcon className="size-3.5" />
            PDF citations
          </div>
          <h3 className="text-lg font-semibold tracking-tight">
            Quotes with page citations
          </h3>
          <p className="text-sm leading-relaxed text-muted-foreground">
            Pull grounded excerpts from native PDFs. See which pages backed the
            answer.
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

      <FadeUp delay={0.12} className={`${TILE_SHELL} gap-4 md:col-span-4`}>
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="flex flex-col gap-1.5">
            <div className="inline-flex w-fit items-center gap-2 rounded-full bg-primary/10 px-2.5 py-1 text-xs font-medium text-primary">
              <SparklesIcon className="size-3.5" />
              Charts &amp; reports
            </div>
            <h3 className="text-lg font-semibold tracking-tight">
              Charts you pin and export
            </h3>
          </div>
          <span className="rounded-lg border border-border/80 bg-muted/50 px-2.5 py-1 text-xs font-medium text-foreground">
            Export PDF / Markdown
          </span>
        </div>
        <div className="rounded-xl border border-border/60 bg-muted/20 p-3">
          <ChartBody chart={OUTCOME_CHART_SPEC} className="h-44" />
        </div>
      </FadeUp>

      <FadeUp delay={0.16} className={`${TILE_SHELL} md:col-span-2`}>
        <div className="flex flex-col gap-2">
          <div className="inline-flex w-fit items-center gap-2 rounded-full bg-primary/10 px-2.5 py-1 text-xs font-medium text-primary">
            <TableIcon className="size-3.5" />
            Clean once
          </div>
          <h3 className="text-lg font-semibold tracking-tight">
            Prep your sheet, then ask freely
          </h3>
          <p className="text-sm leading-relaxed text-muted-foreground">
            Fix empties and normalize types once so every answer starts from
            cleaner frames.
          </p>
        </div>
        <div className="flex flex-wrap gap-2 text-xs">
          <span className="rounded-md bg-muted px-2.5 py-1 text-foreground">
            3 nulls filled
          </span>
          <span className="rounded-md bg-primary/10 px-2.5 py-1 font-medium text-primary">
            Ready to ask
          </span>
        </div>
      </FadeUp>

      <FadeUp delay={0.2} className={`${TILE_SHELL} md:col-span-6`}>
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex max-w-2xl flex-col gap-1.5">
            <div className="inline-flex w-fit items-center gap-2 rounded-full bg-primary/10 px-2.5 py-1 text-xs font-medium text-primary">
              <KeyRoundIcon className="size-3.5" />
              Your keys, optional
            </div>
            <h3 className="text-lg font-semibold tracking-tight">
              Start on server defaults, or bring your own model keys
            </h3>
            <p className="text-sm leading-relaxed text-muted-foreground">
              Use InsightFlow out of the box, then connect Gemini, OpenAI, or
              Anthropic when you want control.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            {["Google Gemini", "OpenAI", "Anthropic", "Server default"].map(
              (provider) => (
                <span
                  key={provider}
                  className="rounded-md border border-border/80 bg-muted/40 px-2.5 py-1 text-xs font-medium text-foreground"
                >
                  {provider}
                </span>
              ),
            )}
          </div>
        </div>
      </FadeUp>
    </div>
  )
}
