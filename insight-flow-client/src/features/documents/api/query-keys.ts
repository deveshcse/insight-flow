export const documentKeys = {
  all: ["documents"] as const,
  list: () => [...documentKeys.all, "list"] as const,
  detail: (id: string) => [...documentKeys.all, "detail", id] as const,
  shareList: (token: string) =>
    [...documentKeys.all, "share", token, "list"] as const,
  shareDetail: (token: string, id: string) =>
    [...documentKeys.all, "share", token, "detail", id] as const,
}
