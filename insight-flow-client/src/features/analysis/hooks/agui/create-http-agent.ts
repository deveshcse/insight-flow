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
