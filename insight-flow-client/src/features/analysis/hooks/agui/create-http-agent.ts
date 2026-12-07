import { HttpAgent } from "@ag-ui/client"

import { env } from "@/config/env"

/** Build a Bearer-authenticated HttpAgent for `/analysis/agui`. */
export function createAguiHttpAgent(token: string, threadId: string) {
  return new HttpAgent({
    url: `${env.NEXT_PUBLIC_API_URL}/analysis/agui`,
    headers: {
      Authorization: `Bearer ${token}`,
    },
    threadId,
  })
}

/** Public share ask — token is the share secret in the path, not a JWT. */
export function createSharedAguiHttpAgent(
  shareToken: string,
  threadId: string
) {
  return new HttpAgent({
    url: `${env.NEXT_PUBLIC_API_URL}/analysis/share/${encodeURIComponent(shareToken)}/agui`,
    threadId,
  })
}
