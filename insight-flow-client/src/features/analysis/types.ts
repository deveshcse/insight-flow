export type AgentStep = {
  agent: string
  status: string
  detail: string
}

export type AskResponse = {
  conversation_id: string
  thread_id: string
  document_id: string
  question: string
  answer: string
  plan_steps: string[]
  sql: string | null
  query_result: {
    sql?: string
    columns?: string[]
    row_count?: number
    rows?: Record<string, unknown>[]
    truncated?: boolean
  } | null
  steps: AgentStep[]
  error: string | null
}

export type AskRequest = {
  question: string
  document_id: string
  conversation_id?: string | null
}
