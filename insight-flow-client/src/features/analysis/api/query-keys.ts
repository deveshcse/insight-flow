export const analysisKeys = {
  all: ["analysis"] as const,
  conversations: () => [...analysisKeys.all, "conversations"] as const,
  conversation: (id: string) =>
    [...analysisKeys.conversations(), id] as const,
  conversationShare: (id: string) =>
    [...analysisKeys.conversation(id), "share"] as const,
  sharedConversation: (token: string) =>
    [...analysisKeys.all, "shared", token] as const,
  suggestions: (documentId: string) =>
    [...analysisKeys.all, "suggestions", documentId] as const,
  llmOptions: () => [...analysisKeys.all, "llm-options"] as const,
}
