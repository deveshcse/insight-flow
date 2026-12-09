export const adminKeys = {
  all: ["admin"] as const,
  users: () => [...adminKeys.all, "users"] as const,
  feedback: () => [...adminKeys.all, "feedback"] as const,
  feedbackDetail: (feedbackId: string) =>
    [...adminKeys.feedback(), feedbackId] as const,
  conversation: (conversationId: string) =>
    [...adminKeys.all, "conversation", conversationId] as const,
}
