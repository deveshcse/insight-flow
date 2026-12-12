import { z } from "zod"

export const createReportTitleSchema = z.object({
  title: z
    .string()
    .trim()
    .min(1, "Report title is required")
    .max(255, "Title is too long"),
})

export type CreateReportTitleInput = z.infer<typeof createReportTitleSchema>

export function buildDeleteReportConfirmSchema(expectedTitle: string) {
  const expected = expectedTitle.trim()
  return z.object({
    confirmation: z
      .string()
      .trim()
      .min(1, "Type the report name to confirm")
      .refine((value) => value === expected, {
        message: "Title must match exactly",
      }),
  })
}

export type DeleteReportConfirmInput = z.infer<
  ReturnType<typeof buildDeleteReportConfirmSchema>
>
