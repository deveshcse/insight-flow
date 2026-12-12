import { z } from "zod"

export const connectDataSourceSchema = z.object({
  name: z.string().trim().min(1, "Name is required").max(255),
  host: z.string().trim().min(1, "Host is required").max(512),
  port: z
    .number({ error: "Port must be a number" })
    .int("Port must be an integer")
    .min(1, "Port must be at least 1")
    .max(65535, "Port must be at most 65535"),
  database_name: z
    .string()
    .trim()
    .min(1, "Database is required")
    .max(255),
  username: z.string().trim().min(1, "Username is required").max(255),
  password: z.string().min(1, "Password is required").max(1024),
  ssl_mode: z.string().trim().min(1, "SSL mode is required").max(32),
})

export type ConnectDataSourceInput = z.infer<typeof connectDataSourceSchema>

export const scheduleFormSchema = z
  .object({
    name: z.string().trim().min(1, "Name is required").max(255),
    frequency: z.enum(["daily", "weekly", "monthly"]),
    time_utc: z
      .string()
      .regex(/^([01]\d|2[0-3]):[0-5]\d$/, "Use HH:MM in 24h UTC (e.g. 09:00)"),
    weekday: z
      .number({ error: "Weekday must be a number" })
      .int()
      .min(0, "Weekday must be 0–6")
      .max(6, "Weekday must be 0–6"),
    day_of_month: z
      .number({ error: "Day of month must be a number" })
      .int()
      .min(1, "Day must be 1–28")
      .max(28, "Day must be 1–28"),
    questions_text: z.string(),
  })
  .superRefine((data, ctx) => {
    const questions = data.questions_text
      .split("\n")
      .map((line) => line.trim())
      .filter(Boolean)
    if (questions.length === 0) {
      ctx.addIssue({
        code: "custom",
        message: "Add at least one question (one per line)",
        path: ["questions_text"],
      })
    }
    if (questions.length > 20) {
      ctx.addIssue({
        code: "custom",
        message: "At most 20 questions per schedule",
        path: ["questions_text"],
      })
    }
  })

export type ScheduleFormInput = z.infer<typeof scheduleFormSchema>

export function questionsFromText(text: string): { question: string }[] {
  return text
    .split("\n")
    .map((line) => line.trim())
    .filter(Boolean)
    .map((question) => ({ question }))
}
