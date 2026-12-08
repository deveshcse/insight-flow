import { isAxiosError } from "axios"

type ProblemBody = {
  detail?: unknown
  title?: unknown
  code?: unknown
  errors?: unknown
}

function messageFromValidationItem(item: unknown): string | null {
  if (typeof item === "string" && item.trim()) return item.trim()
  if (!item || typeof item !== "object") return null
  const message = "msg" in item ? item.msg : null
  return typeof message === "string" && message.trim() ? message.trim() : null
}

function messageFromDetail(detail: unknown): string | null {
  if (typeof detail === "string" && detail.trim()) return detail.trim()
  if (!Array.isArray(detail)) return null
  const parts = detail
    .map(messageFromValidationItem)
    .filter((part): part is string => Boolean(part))
  return parts.length > 0 ? parts.join("; ") : null
}

/** Prefer RFC 9457–style `detail`, then validation `errors`, then `title`. */
export function apiErrorMessage(error: unknown, fallback: string): string {
  if (!isAxiosError(error)) return fallback

  if (!error.response) {
    return "Unable to reach the server. Check your connection, or verify the API allows this site (CORS)."
  }

  const body = (error.response.data ?? {}) as ProblemBody

  if (Array.isArray(body.errors)) {
    const parts = body.errors
      .map(messageFromValidationItem)
      .filter((part): part is string => Boolean(part))
    if (parts.length > 0) return parts.join("; ")
  }

  const fromDetail = messageFromDetail(body.detail)
  if (fromDetail) return fromDetail

  if (typeof body.title === "string" && body.title.trim()) {
    return body.title.trim()
  }

  return fallback
}
