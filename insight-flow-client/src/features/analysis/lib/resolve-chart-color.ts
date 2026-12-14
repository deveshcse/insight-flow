/** Map LLM chart color tokens → CSS vars (Tailwind theme). */

export const CHART_COLOR_TOKENS = [
  "positive",
  "negative",
  "warning",
  "info",
  "chart-1",
  "chart-2",
  "chart-3",
  "chart-4",
  "chart-5",
] as const

export type ChartColorToken = (typeof CHART_COLOR_TOKENS)[number]

const TOKEN_SET = new Set<string>(CHART_COLOR_TOKENS)

export function isChartColorToken(value: unknown): value is ChartColorToken {
  return typeof value === "string" && TOKEN_SET.has(value)
}

export function chartColorCssVar(token: ChartColorToken): string {
  return `var(--chart-${token})`
}

export function resolveChartColor(
  seriesColors: Record<string, string> | null | undefined,
  key: string,
  index: number
): string {
  const token = seriesColors?.[key]
  if (isChartColorToken(token)) {
    return chartColorCssVar(token)
  }
  const fallback = ((index % 5) + 1) as 1 | 2 | 3 | 4 | 5
  return `var(--chart-${fallback})`
}
