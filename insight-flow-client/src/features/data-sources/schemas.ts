import { z } from "zod"

/** libpq sslmode values offered in the connect dialog. */
export const SSL_MODES = [
  "disable",
  "allow",
  "prefer",
  "require",
  "verify-ca",
  "verify-full",
] as const

export type SslMode = (typeof SSL_MODES)[number]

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
  ssl_mode: z.enum(SSL_MODES, { error: "Choose an SSL mode" }),
})

export type ConnectDataSourceInput = z.infer<typeof connectDataSourceSchema>

export const scheduleQuestionSchema = z.object({
  text: z.string().trim().min(1, "Question is required").max(4000),
})

export const scheduleFormSchema = z.object({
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
  questions: z
    .array(scheduleQuestionSchema)
    .min(1, "Add at least one question")
    .max(20, "At most 20 questions per schedule"),
})

export type ScheduleFormInput = z.infer<typeof scheduleFormSchema>

export function scheduleQuestionsPayload(
  questions: ScheduleFormInput["questions"]
): { question: string }[] {
  return questions.map(({ text }) => ({ question: text.trim() }))
}

/** Append suggestions; keep typed rows; skip blanks/dupes; cap at schema max. */
export function mergeSuggestedQuestions(
  existing: ScheduleFormInput["questions"],
  suggestions: string[],
  max = 20
): ScheduleFormInput["questions"] {
  const kept = existing.filter((q) => q.text.trim().length > 0)
  const seen = new Set(kept.map((q) => q.text.trim().toLowerCase()))
  const additions: { text: string }[] = []
  for (const raw of suggestions) {
    const text = raw.trim()
    if (!text) continue
    const key = text.toLowerCase()
    if (seen.has(key)) continue
    seen.add(key)
    additions.push({ text })
  }
  const merged = [...kept, ...additions].slice(0, max)
  return merged.length > 0 ? merged : [{ text: "" }]
}
