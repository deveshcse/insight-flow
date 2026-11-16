export const analysisKeys = {
  all: ["analysis"] as const,
  conversations: () => [...analysisKeys.all, "conversations"] as const,
  conversation: (id: string) =>
    [...analysisKeys.conversations(), id] as const,
}
