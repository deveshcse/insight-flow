export type AgentStep = {
  agent: string
  status: string
  detail: string
}

export type ChartType =
  | "bar"
  | "horizontal_bar"
  | "stacked_bar"
  | "line"
  | "area"
  | "pie"
  | "scatter"
  | "histogram"
  | "waterfall"
  | "table"

export type ChartSpec = {
  /** Stable id for report dedupe (message_id + chart id). */
  id?: string | null
  type: ChartType
  title?: string | null
  x_key?: string | null
  y_keys?: string[]
  name_key?: string | null
  value_key?: string | null
  /** Series/category name → Tailwind chart token id. */
  series_colors?: Record<string, string> | null
  data: Record<string, unknown>[]
}

export type AskResponse = {
  conversation_id: string
  thread_id: string
  document_id: string
  document_ids?: string[]
  question: string
  answer: string
  plan_steps: string[]
  explorer_code: string | null
  query_result: Record<string, unknown> | null
  charts: ChartSpec[]
  steps: AgentStep[]
  used_documents?: Array<Record<string, unknown>>
  error: string | null
}

export type AskRequest = {
  question: string
  document_id?: string
  document_ids?: string[]
  conversation_id?: string | null
}

export type ConversationDocument = {
  id: string
  filename: string
  file_type?: string | null
  columns_configured_at?: string | null
  rag_status?: string | null
}

export type ConversationShareCreate = {
  conversation_id: string
  token: string
  path: string
  allow_ask: boolean
  created_at: string
}

export type ConversationShareStatus = {
  conversation_id: string
  active: boolean
  allow_ask: boolean
  created_at?: string | null
}

export type Conversation = {
  id: string
  document_id: string | null
  title: string | null
  thread_id: string
  created_at: string
  updated_at: string
  documents?: ConversationDocument[]
}

export type ConversationMessage = {
  id: string
  role: string
  content: string
  meta: Record<string, unknown> | null
  created_at: string
}

export type ConversationDetail = Conversation & {
  messages: ConversationMessage[]
}

export type SharedConversationDetail = ConversationDetail & {
  allow_ask: boolean
  share_created_at?: string | null
}

export type SuggestedQuestion = {
  label: string
  question: string
}

export type SuggestionsResponse = {
  document_id: string
  suggestions: SuggestedQuestion[]
}

export type LlmOption = {
  id: string
  provider: string
  model: string
  label: string
}

export type LlmOptionsResponse = {
  default_id: string | null
  default_provider: string
  default_model: string
  options: LlmOption[]
}

export type ChatMessage = {
  id: string
  role: "user" | "assistant" | "system"
  content: string
  charts?: ChartSpec[]
  nextQuestion?: SuggestedQuestion | null
  steps?: LiveStep[]
  toolCode?: string | null
  sourceDocumentId?: string | null
  sourceDocumentName?: string | null
  pending?: boolean
}

export type LiveStep = {
  name: string
  status: "running" | "completed" | "failed" | "pending" | "awaiting_approval"
  detail?: string
}

export type HitlApproval = {
  interruptId: string
  reason: string
  message?: string | null
  metadata?: Record<string, unknown> | null
  conversationId: string
  documentIds: string[]
}

export type LiveToolCall = {
  id: string
  name: string
  args: string
  status: "running" | "completed" | "failed"
}
