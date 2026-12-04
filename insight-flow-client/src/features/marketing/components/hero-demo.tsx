"use client"

import { useEffect, useState } from "react"
import { CheckIcon, FileSpreadsheetIcon, PinIcon, SendHorizontalIcon } from "lucide-react"

import { Button } from "@/components/ui/button"
import { ChartBody } from "@/features/analysis/components/analysis-chart-body"
import type { ChartSpec } from "@/features/analysis/types"

const QUESTION = "Top regions by Q4 revenue?"
const ANSWER =
  "North America led Q4 at $1.42M (+18%), followed by EMEA at $980K and APAC at $740K."
const ANSWER_WORDS = ANSWER.split(" ")

const HERO_CHART_SPEC: ChartSpec = {
  type: "bar",
  title: "Q4 Revenue ($K)",
  x_key: "region",
  y_keys: ["revenue"],
  data: [
    { region: "NA", revenue: 1420 },
    { region: "EMEA", revenue: 980 },
    { region: "APAC", revenue: 740 },
    { region: "LATAM", revenue: 460 },
  ],
}

type DemoPhase = "typing" | "profiling" | "analyzing" | "streaming" | "chart" | "pinned"

/** Tailwind-only animated hero product demo using the real ChartBody (zero CLS). */
export function HeroDemo() {
  const [phase, setPhase] = useState<DemoPhase>("pinned")
  const [typedCount, setTypedCount] = useState(0)
  const [wordCount, setWordCount] = useState(ANSWER_WORDS.length)

  useEffect(() => {
    const prefersReduced =
      typeof window !== "undefined" &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches
    if (prefersReduced) return

    let cancelled = false
    const sleep = (ms: number) =>
      new Promise<void>((resolve) => {
        setTimeout(resolve, ms)
      })

    async function loop() {
      while (!cancelled) {
        setPhase("typing")
        setTypedCount(0)
        setWordCount(0)
        await sleep(500)

        for (let i = 1; i <= QUESTION.length && !cancelled; i++) {
          setTypedCount(i)
          await sleep(38)
        }
        await sleep(320)
        if (cancelled) break

        setPhase("profiling")
        await sleep(800)
        if (cancelled) break

        setPhase("analyzing")
        await sleep(850)
        if (cancelled) break

        setPhase("streaming")
        for (let i = 1; i <= ANSWER_WORDS.length && !cancelled; i++) {
          setWordCount(i)
          await sleep(45)
        }
        await sleep(280)
        if (cancelled) break

        setPhase("chart")
        await sleep(950)
        if (cancelled) break

        setPhase("pinned")
        await sleep(3200)
      }
    }

    loop()
    return () => {
      cancelled = true
    }
  }, [])

  const isSent = phase !== "typing"
  const isWorking = phase === "profiling" || phase === "analyzing"
  const hasAnswer = phase === "streaming" || phase === "chart" || phase === "pinned"
  const showChart = phase === "chart" || phase === "pinned"
  const isPinned = phase === "pinned"

  return (
    <div className="flex h-[420px] w-full flex-col overflow-hidden rounded-2xl border border-border/70 bg-card shadow-sm">
      {/* Window chrome */}
      <div className="flex h-10 shrink-0 items-center justify-between border-b border-border/60 bg-muted/40 px-4">
        <div className="flex items-center gap-1.5">
          <span className="size-2.5 rounded-full bg-border" />
          <span className="size-2.5 rounded-full bg-border" />
          <span className="size-2.5 rounded-full bg-border" />
        </div>
        <span className="text-xs font-medium text-muted-foreground">Insight Flow</span>
        <span className="w-10" aria-hidden />
      </div>

      {/* Chat body (fixed flex-1 so height never shifts) */}
      <div className="flex min-h-0 flex-1 flex-col justify-between p-4">
        <div className="flex min-h-0 flex-1 flex-col justify-end gap-3 overflow-hidden">
          {isSent && (
            <div className="flex justify-end">
              <div className="max-w-[82%] rounded-2xl bg-muted px-3.5 py-2 text-xs font-medium text-foreground">
                {QUESTION}
              </div>
            </div>
          )}

          {isWorking && (
            <div className="inline-flex items-center gap-2 text-xs text-muted-foreground">
              <span className="size-2 animate-pulse rounded-full bg-primary" />
              <span>
                {phase === "profiling"
                  ? "Profiling q4_revenue.csv…"
                  : "Running Python analysis…"}
              </span>
            </div>
          )}

          {hasAnswer && (
            <div className="flex flex-col gap-2.5">
              <p className="text-xs leading-relaxed text-foreground">
                {ANSWER_WORDS.slice(0, wordCount).join(" ")}
              </p>

              <div
                className={`rounded-xl border border-border/70 bg-muted/30 p-2.5 transition-opacity duration-300 ${
                  showChart ? "opacity-100" : "pointer-events-none opacity-0"
                }`}
              >
                <div className="mb-1.5 flex items-center justify-between gap-2">
                  <span className="text-[11px] font-semibold text-foreground">
                    Q4 Revenue ($K)
                  </span>
                  <Button
                    type="button"
                    size="xs"
                    variant={isPinned ? "default" : "outline"}
                    className="pointer-events-none h-6 gap-1 px-2 text-[11px]"
                  >
                    {isPinned ? (
                      <>
                        <CheckIcon className="size-3" />
                        Pinned to Q4 Review
                      </>
                    ) : (
                      <>
                        <PinIcon className="size-3" />
                        Pin to report
                      </>
                    )}
                  </Button>
                </div>
                <ChartBody chart={HERO_CHART_SPEC} className="h-28" />
              </div>
            </div>
          )}
        </div>

        {/* Composer */}
        <div className="mt-3 flex shrink-0 flex-col gap-2 border-t border-border/60 pt-3">
          <div className="inline-flex w-fit items-center gap-1.5 rounded-md border border-border/70 bg-muted/50 px-2 py-0.5 text-[11px] text-muted-foreground">
            <FileSpreadsheetIcon className="size-3 text-primary" />
            q4_revenue.csv
          </div>
          <div className="flex h-9 items-center justify-between rounded-lg border border-border/80 bg-background px-3 text-xs">
            <span className={typedCount > 0 && !isSent ? "text-foreground" : "text-muted-foreground"}>
              {!isSent && typedCount > 0
                ? QUESTION.slice(0, typedCount)
                : "Ask your CSVs or PDFs…"}
            </span>
            <SendHorizontalIcon className="size-3.5 text-muted-foreground" />
          </div>
        </div>
      </div>
    </div>
  )
}
