import type {
  ChartSpec,
  ChartType,
  SuggestedQuestion,
} from "@/features/analysis/types"

const CHART_TYPES = new Set<ChartType>([
  "bar",
  "horizontal_bar",
  "stacked_bar",
  "line",
  "area",
  "pie",
  "scatter",
  "histogram",
  "waterfall",
  "table",
])

export function parseCharts(value: unknown): ChartSpec[] {
  if (!Array.isArray(value)) return []
  return value
    .map((item, index) => normalizeChart(item, index))
    .filter((item): item is ChartSpec => item != null)
}

function resolveChartId(
  raw: Record<string, unknown>,
  type: ChartType,
  index: number
): string {
  const existing = String(raw.id || "").trim()
  if (existing) return existing
  const title = String(raw.title || "")
  return `legacy:${index}:${type}:${title}`
}

function normalizeChart(value: unknown, index: number): ChartSpec | null {
  if (!value || typeof value !== "object") return null
  const raw = value as Record<string, unknown>
  const type = String(raw.type || "").toLowerCase() as ChartType
  if (!CHART_TYPES.has(type)) return null
  const data = Array.isArray(raw.data)
    ? (raw.data.filter(
        (row) => row && typeof row === "object"
      ) as Record<string, unknown>[])
    : []
  const yKeys = Array.isArray(raw.y_keys)
    ? raw.y_keys.map(String)
    : Array.isArray(raw.yKeys)
      ? raw.yKeys.map(String)
      : []
  const seriesColorsRaw =
    raw.series_colors && typeof raw.series_colors === "object"
      ? (raw.series_colors as Record<string, unknown>)
      : raw.seriesColors && typeof raw.seriesColors === "object"
        ? (raw.seriesColors as Record<string, unknown>)
        : null
  const series_colors = seriesColorsRaw
    ? Object.fromEntries(
        Object.entries(seriesColorsRaw).map(([key, value]) => [
          String(key),
          String(value),
        ])
      )
    : undefined

  return {
    id: resolveChartId(raw, type, index),
    type,
    title: (raw.title as string | null | undefined) ?? null,
    x_key: (raw.x_key as string | null | undefined) ??
      (raw.xKey as string | null | undefined) ??
      null,
    y_keys: yKeys,
    name_key: (raw.name_key as string | null | undefined) ??
      (raw.nameKey as string | null | undefined) ??
      null,
    value_key: (raw.value_key as string | null | undefined) ??
      (raw.valueKey as string | null | undefined) ??
      null,
    series_colors,
    data: data.slice(0, 50),
  }
}

export function chartsFromMeta(meta: Record<string, unknown> | null | undefined) {
  if (!meta) return []
  return parseCharts(meta.charts)
}

export function nextQuestionFromMeta(
  meta: Record<string, unknown> | null | undefined
): SuggestedQuestion | null {
  if (!meta) return null
  const raw = meta.next_question
  if (!raw || typeof raw !== "object") return null
  const item = raw as Record<string, unknown>
  const question = String(item.question || "").trim()
  if (!question) return null
  return {
    label: String(item.label || "").trim() || question.slice(0, 40),
    question,
  }
}
