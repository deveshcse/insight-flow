"use client"

import { LlmProviderKeyCard } from "@/features/settings/components/llm-provider-key-card"
import { useLlmCredentialsList } from "@/features/settings/hooks/use-llm-credentials"

export function LlmKeysSettings() {
  const query = useLlmCredentialsList()

  if (query.isLoading) {
    return (
      <p className="text-muted-foreground text-sm">Loading LLM providers…</p>
    )
  }

  if (query.isError) {
    return (
      <p className="text-destructive text-sm">
        Could not load LLM credentials. Try again.
      </p>
    )
  }

  const providers = query.data?.providers || []

  return (
    <div>
      <header className="mb-6 space-y-1">
        <h1 className="text-xl font-semibold tracking-tight">LLM API keys</h1>
        <p className="text-muted-foreground max-w-2xl text-sm">
          Bring your own keys for Google, OpenAI, Anthropic, Groq, OpenRouter,
          Mistral, or Azure. Keys are encrypted at rest and never shown again
          after you save them.
        </p>
      </header>
      <div>
        {providers.map((credential) => (
          <LlmProviderKeyCard
            key={credential.provider}
            credential={credential}
          />
        ))}
      </div>
    </div>
  )
}
