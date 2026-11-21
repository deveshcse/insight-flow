export const settingsKeys = {
  all: ["settings"] as const,
  llmCredentials: () => [...settingsKeys.all, "llm-credentials"] as const,
}
