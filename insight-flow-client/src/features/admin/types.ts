export type AdminUserRow = {
  id: string
  email: string
  name: string | null
  is_active: boolean
  is_admin: boolean
  created_at: string
}

export type AdminUserListResponse = {
  users: AdminUserRow[]
}

export type UsageMoneyTotals = {
  estimated_cost_usd: number | null
  server_cost_usd: number | null
  byok_cost_usd: number | null
}

export type UsageAskPathRow = {
  ask_path: string
  ask_count: number
  server_cost_usd: number | null
  byok_cost_usd: number | null
  avg_server_cost_usd: number | null
}

export type UsageModelRow = {
  provider: string
  model: string
  call_kind: string
  call_count: number
  input_tokens: number | null
  output_tokens: number | null
  estimated_cost_usd: number | null
  server_cost_usd: number | null
}

export type UsageSummaryResponse = {
  ask_count: number
  distinct_users: number
  chat_call_count: number
  embed_call_count: number
  input_tokens: number | null
  output_tokens: number | null
  total_tokens: number | null
  totals: UsageMoneyTotals
  avg_server_cost_usd: number | null
  p50_server_cost_usd: number | null
  p90_server_cost_usd: number | null
  by_ask_path: UsageAskPathRow[]
  by_model: UsageModelRow[]
}

export type UsageUserRow = {
  user_id: string
  email: string
  name: string | null
  ask_count: number
  chat_call_count: number
  embed_call_count: number
  server_cost_usd: number | null
  byok_cost_usd: number | null
  avg_server_cost_usd: number | null
  last_ask_at: string | null
}

export type UsageUserListResponse = {
  items: UsageUserRow[]
}

export type UsageRunRow = {
  id: string
  run_id: string
  user_id: string
  user_email: string
  user_name: string | null
  conversation_id: string | null
  message_id: string | null
  ask_path: string
  primary_provider: string | null
  primary_model: string | null
  chat_call_count: number
  embed_call_count: number
  input_tokens: number | null
  output_tokens: number | null
  total_tokens: number | null
  estimated_cost_usd: number | null
  server_cost_usd: number | null
  byok_cost_usd: number | null
  created_at: string
}

export type UsageRunListResponse = {
  items: UsageRunRow[]
}
