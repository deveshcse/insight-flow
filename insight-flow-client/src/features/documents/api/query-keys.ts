export const documentKeys = {
  all: ["documents"] as const,
  list: () => [...documentKeys.all, "list"] as const,
  detail: (id: string) => [...documentKeys.all, "detail", id] as const,
  rows: (id: string, offset: number, limit: number) =>
    [...documentKeys.all, "rows", id, offset, limit] as const,
  rowsInfinite: (
    id: string,
    limit: number,
    startOffset = 0,
    status: "all" | "keep" | "ignore" = "all"
  ) =>
    [
      ...documentKeys.all,
      "rows",
      id,
      "infinite",
      limit,
      startOffset,
      status,
    ] as const,
}
