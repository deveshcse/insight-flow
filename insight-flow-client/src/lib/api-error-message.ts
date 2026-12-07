import { isAxiosError } from "axios"

export function apiErrorMessage(error: unknown, fallback: string): string {
  if (!isAxiosError(error)) return fallback
  if (!error.response) {
    return "Unable to reach the server. Check your connection, or verify the API allows this site (CORS)."
  }
  const detail = error.response.data?.detail
  if (typeof detail === "string" && detail.trim()) return detail.trim()
  return fallback
}
