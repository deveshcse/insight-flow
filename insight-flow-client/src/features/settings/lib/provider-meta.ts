export type ProviderMeta = {
  hint: string
  docsUrl: string
  docsLabel: string
}

export const PROVIDER_META: Record<string, ProviderMeta> = {
  google: {
    hint: "Google AI Studio key for Gemini models.",
    docsUrl: "https://aistudio.google.com/app/apikey",
    docsLabel: "Get a Gemini key",
  },
  openai: {
    hint: "Project API key from the OpenAI platform.",
    docsUrl: "https://platform.openai.com/api-keys",
    docsLabel: "OpenAI keys",
  },
  anthropic: {
    hint: "Claude Console key (starts with sk-ant-).",
    docsUrl: "https://platform.claude.com/settings/keys",
    docsLabel: "Anthropic keys",
  },
  groq: {
    hint: "GroqCloud key for Llama and other fast models.",
    docsUrl: "https://console.groq.com/keys",
    docsLabel: "Groq keys",
  },
  openrouter: {
    hint: "One key for many upstream models via OpenRouter.",
    docsUrl: "https://openrouter.ai/keys",
    docsLabel: "OpenRouter keys",
  },
  mistral: {
    hint: "La Plateforme key for Mistral models.",
    docsUrl: "https://console.mistral.ai/api-keys",
    docsLabel: "Mistral keys",
  },
  azure: {
    hint: "Azure OpenAI resource key plus endpoint URL.",
    docsUrl:
      "https://learn.microsoft.com/azure/ai-services/openai/how-to/create-resource",
    docsLabel: "Azure setup",
  },
}
