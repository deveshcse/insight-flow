export const feedbackKeys = {
  all: ["feedback"] as const,
  submitted: (messageId: string) =>
    [...feedbackKeys.all, "submitted", messageId] as const,
}
