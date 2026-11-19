export type LlmChoice = {
  id: string
  provider: string
  model: string
  label?: string
}

const STORAGE_KEY = "insightflow.llm"

export function readLlmPreference(): LlmChoice | null {
  if (typeof window === "undefined") return null
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY)
    if (!raw) return null
    const parsed = JSON.parse(raw) as Partial<LlmChoice>
    if (!parsed?.provider || !parsed?.model) return null
    return {
      id: parsed.id || `${parsed.provider}:${parsed.model}`,
      provider: String(parsed.provider),
      model: String(parsed.model),
      label: parsed.label ? String(parsed.label) : undefined,
    }
  } catch {
    return null
  }
}

export function writeLlmPreference(choice: LlmChoice) {
  if (typeof window === "undefined") return
  window.localStorage.setItem(
    STORAGE_KEY,
    JSON.stringify({
      id: choice.id,
      provider: choice.provider,
      model: choice.model,
      label: choice.label,
    })
  )
}
