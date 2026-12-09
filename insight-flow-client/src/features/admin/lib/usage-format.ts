export function formatUsd(value: number | null | undefined): string {
  if (value == null || Number.isNaN(value)) return "—"
  if (Math.abs(value) < 0.0001 && value !== 0) {
    return `$${value.toExponential(2)}`
  }
  return `$${value.toFixed(4)}`
}

export function formatCount(value: number | null | undefined): string {
  if (value == null) return "—"
  return value.toLocaleString()
}

export function formatUsageWhen(iso: string | null | undefined): string {
  if (!iso) return "—"
  const date = new Date(iso)
  if (Number.isNaN(date.getTime())) return "—"
  return date.toLocaleString(undefined, {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  })
}

export function askPathLabel(path: string): string {
  const labels: Record<string, string> = {
    csv: "CSV analysis",
    pdf: "PDF ask",
    chat: "Conversational",
    reuse: "Answer reuse",
    suggest: "Suggestions",
    unknown: "Unknown",
  }
  return labels[path] ?? path
}
