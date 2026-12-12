import { z } from "zod"

export function buildLlmKeySchema(requiresBaseUrl: boolean) {
  return z
    .object({
      api_key: z.string().min(1, "API key is required"),
      base_url: z.string(),
      organization_id: z.string(),
      project_id: z.string(),
      workspace_id: z.string(),
    })
    .superRefine((data, ctx) => {
      if (requiresBaseUrl && !data.base_url.trim()) {
        ctx.addIssue({
          code: "custom",
          message: "Endpoint URL is required",
          path: ["base_url"],
        })
      }
      if (data.base_url.trim()) {
        try {
          // eslint-disable-next-line no-new
          new URL(data.base_url.trim())
        } catch {
          ctx.addIssue({
            code: "custom",
            message: "Enter a valid URL",
            path: ["base_url"],
          })
        }
      }
    })
}

export type LlmKeyFormInput = z.infer<ReturnType<typeof buildLlmKeySchema>>
