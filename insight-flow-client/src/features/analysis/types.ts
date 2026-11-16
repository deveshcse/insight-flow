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
  explorer_code: string | null
  query_result: Record<string, unknown> | null
  steps: AgentStep[]
  error: string | null
}

export type AskRequest = {
  question: string
  document_id: string
  conversation_id?: string | null
}

export type Conversation = {
  id: string
  document_id: string | null
  title: string | null
  thread_id: string
  created_at: string
  updated_at: string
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

export type ChatMessage = {
  id: string
  role: "user" | "assistant" | "system"
  content: string
}

export type LiveStep = {
  name: string
  status: "running" | "completed" | "failed"
  detail?: string
}
