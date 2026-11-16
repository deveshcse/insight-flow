import type {
  ChartSpec,
  ChartType,
  SuggestedQuestion,
} from "@/features/analysis/types"

const CHART_TYPES = new Set<ChartType>(["bar", "line", "area", "pie", "table"])

export function parseCharts(value: unknown): ChartSpec[] {
  if (!Array.isArray(value)) return []
  return value
    .map((item) => normalizeChart(item))
    .filter((item): item is ChartSpec => item != null)
}

function normalizeChart(value: unknown): ChartSpec | null {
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

  return {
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
