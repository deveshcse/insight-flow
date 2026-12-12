import type {
  ChatMessage,
  ConversationMessage,
  SuggestedQuestion,
} from "@/features/analysis/types"

const STEP_TITLES: Record<string, string> = {
  data_prep: "Data prep",
  discovery: "Discovery",
  planner: "Planner",
  approval_gate: "Approval",
  csv_explorer: "CSV Explorer",
  critic: "Critic",
  synthesizer: "Synthesizer",
  agent: "Agent",
  schema_inspect: "Schema",
  run_readonly_sql: "SQL",
}

const STEP_ACTIONS: Record<string, string> = {
  data_prep: "Loading CSVs and running STEP 0 data quality",
  discovery: "Publishing schema from the STEP 0 profile",
  planner: "Planning how to answer the question",
  approval_gate: "Waiting for your approval on a large analysis",
  csv_explorer: "Writing and running pandas analysis",
  critic: "Verifying the analysis against the question",
  synthesizer: "Writing the final answer",
  agent: "Choosing the next analysis tool",
  schema_inspect: "Inspecting database schema",
  run_readonly_sql: "Running read-only SQL",
}

export function stepTitle(name: string) {
  return STEP_TITLES[name] || name
}

export function stepAction(name: string) {
  return STEP_ACTIONS[name] || name
}

export function stepStatusLabel(name: string) {
  return `${stepTitle(name)} · ${stepAction(name)}`
}

export function formatAguiError(error: unknown): string {
  if (error instanceof TypeError) {
    const message = error.message || ""
    if (/failed to fetch|networkerror|load failed/i.test(message)) {
      return "Could not reach the API. Check that the server is running and try again."
    }
  }
  if (error instanceof Error) {
    const message = error.message.trim()
    if (!message) return "Analysis failed. Please try again."
    if (/failed to fetch|networkerror|load failed|getaddrinfo/i.test(message)) {
      return "Could not reach the API. Check that the server is running and try again."
    }
    if (/503|unavailable|database/i.test(message)) {
      return message
    }
    return message
  }
  return "Analysis failed. Please try again."
}

export function toConversationMessage(
  message: ChatMessage
): ConversationMessage {
  const meta: Record<string, unknown> = {}
  if (message.charts?.length) meta.charts = message.charts
  if (message.nextQuestion) meta.next_question = message.nextQuestion
  if (message.toolCode?.trim()) meta.explorer_code = message.toolCode.trim()
  return {
    id: message.id,
    role: message.role,
    content: message.content,
    meta: Object.keys(meta).length ? meta : null,
    created_at: new Date().toISOString(),
  }
}

export function parseSuggestedQuestion(
  value: unknown
): SuggestedQuestion | null {
  if (!value || typeof value !== "object") return null
  const raw = value as Record<string, unknown>
  const question = String(raw.question || "").trim()
  if (!question) return null
  const label = String(raw.label || "").trim() || question.slice(0, 40)
  return { label, question }
}
