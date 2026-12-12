import { z } from "zod"

export const createReportTitleSchema = z.object({
  title: z
    .string()
    .trim()
    .min(1, "Report title is required")
    .max(255, "Title is too long"),
})

export type CreateReportTitleInput = z.infer<typeof createReportTitleSchema>
