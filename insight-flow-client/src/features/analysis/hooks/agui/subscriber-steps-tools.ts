import { stepAction, stepStatusLabel } from "./helpers"
import type { SubscriberDeps } from "./types"

/** STEP_* and ToolCall* AG-UI handlers. */
export function createStepsToolsHandlers(deps: SubscriberDeps) {
  const { setStatusLabel, setLiveSteps, setLiveTools, toolArgsRef } = deps

  return {
    onStepStartedEvent: ({ event }: { event: { stepName: string } }) => {
      const name = event.stepName
      setStatusLabel(stepStatusLabel(name))
      setLiveSteps((prev) => {
        const withoutFuture = prev.filter(
          (s) =>
            s.name !== name &&
            s.name !== "bootstrap" &&
            s.status !== "pending"
        )
        const exists = withoutFuture.some((s) => s.name === name)
        if (exists) {
          return withoutFuture.map((s) =>
            s.name === name
              ? {
                  ...s,
                  status: "running" as const,
                  detail: stepAction(name),
                }
              : s.status === "running"
                ? { ...s, status: "completed" as const }
                : s
          )
        }
        return [
          ...withoutFuture.map((s) =>
            s.status === "running"
              ? { ...s, status: "completed" as const }
              : s
          ),
          {
            name,
            status: "running" as const,
            detail: stepAction(name),
          },
        ]
      })
    },
    onStepFinishedEvent: ({
      event,
    }: {
      event: {
        stepName: string
        metadata?: { detail?: string; status?: string }
      }
    }) => {
      const name = event.stepName
      const meta = event.metadata
      const detail = meta?.detail || stepAction(name)
      const failed = meta?.status === "failed"
      const awaiting = meta?.status === "pending"
      setLiveSteps((prev) => {
        const status = failed
          ? ("failed" as const)
          : awaiting
            ? ("awaiting_approval" as const)
            : ("completed" as const)
        const exists = prev.some((s) => s.name === name)
        if (!exists) {
          return [...prev, { name, status, detail }]
        }
        return prev.map((s) =>
          s.name === name ? { ...s, status, detail } : s
        )
      })
      if (awaiting) {
        setStatusLabel("Waiting for your approval…")
      }
    },
    onToolCallStartEvent: ({
      event,
    }: {
      event: { toolCallId: string; toolCallName: string }
    }) => {
      toolArgsRef.current[event.toolCallId] = ""
      setLiveTools((prev) => [
        ...prev.filter((t) => t.id !== event.toolCallId),
        {
          id: event.toolCallId,
          name: event.toolCallName,
          args: "",
          status: "running",
        },
      ])
      setStatusLabel(`CSV Explorer · Running ${event.toolCallName}…`)
    },
    onToolCallArgsEvent: ({
      event,
    }: {
      event: { toolCallId: string; delta: string }
    }) => {
      const next = `${toolArgsRef.current[event.toolCallId] || ""}${event.delta}`
      toolArgsRef.current[event.toolCallId] = next
      setLiveTools((prev) =>
        prev.map((t) =>
          t.id === event.toolCallId ? { ...t, args: next } : t
        )
      )
    },
    onToolCallEndEvent: ({ event }: { event: { toolCallId: string } }) => {
      setLiveTools((prev) =>
        prev.map((t) =>
          t.id === event.toolCallId ? { ...t, status: "completed" } : t
        )
      )
    },
  }
}
