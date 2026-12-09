export const adminKeys = {
  all: ["admin"] as const,
  users: () => [...adminKeys.all, "users"] as const,
  feedback: () => [...adminKeys.all, "feedback"] as const,
}
