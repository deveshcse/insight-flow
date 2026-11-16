"use client"

import {
  CheckIcon,
  CircleIcon,
  LoaderCircleIcon,
  SparklesIcon,
  TerminalIcon,
  XIcon,
} from "lucide-react"

import {
  CodeBlock,
  CodeBlockContent,
  CodeBlockCopyButton,
  CodeBlockHeader,
  CodeBlockTitle,
} from "@/components/ui/code-block"
import {
  Trace,
  TraceCollapsible,
  TraceCollapsibleContent,
  TraceCollapsibleTrigger,
  TraceDescription,
  TraceIcon,
  TraceLine,
  TraceTitle,
} from "@/components/ui/trace"
import type { LiveStep, LiveToolCall } from "@/features/analysis/types"

type AgentTraceProps = {
  steps: LiveStep[]
  tools?: LiveToolCall[]
  statusLabel?: string | null
}

const STEP_TITLES: Record<string, string> = {
  discovery: "Discovery",
  planner: "Planner",
  csv_explorer: "CSV Explorer",
  synthesizer: "Synthesizer",
  bootstrap: "Bootstrap",
}

function stepStatus(
  status: LiveStep["status"]
): "running" | "error" | "pending" | undefined {
  if (status === "running") return "running"
  if (status === "failed") return "error"
  if (status === "pending") return "pending"
  return undefined
}

function stepDisplayName(name: string) {
  return STEP_TITLES[name] || name
}

function StepGlyph({ status }: { status: LiveStep["status"] }) {
  if (status === "running") {
    return <LoaderCircleIcon className="animate-spin" />
  }
  if (status === "failed") {
    return <XIcon />
  }
  if (status === "completed") {
    return <CheckIcon />
  }
  return <CircleIcon />
}

export function AgentTrace({
  steps,
  tools = [],
  statusLabel,
}: AgentTraceProps) {
  const hasSteps = steps.length > 0
  if (!hasSteps && !tools.length && !statusLabel) return null

  return (
    <Trace className="w-full max-w-full">
      {!hasSteps && statusLabel ? (
        <TraceLine status="running">
          <TraceIcon>
            <SparklesIcon />
          </TraceIcon>
          <TraceTitle>{statusLabel}</TraceTitle>
        </TraceLine>
      ) : null}

      {steps.map((step) => (
        <TraceLine
          key={step.name}
          status={stepStatus(step.status)}
          className={
            step.status === "running"
              ? "text-foreground **:data-[slot=trace-description]:text-foreground/70"
              : undefined
          }
        >
          <TraceIcon>
            <StepGlyph status={step.status} />
          </TraceIcon>
          <TraceTitle>{stepDisplayName(step.name)}</TraceTitle>
          <TraceDescription>
            {step.status === "running" && step.detail
              ? `Running — ${step.detail}`
              : step.detail}
          </TraceDescription>
        </TraceLine>
      ))}

      {tools.map((tool) => (
        <TraceCollapsible key={tool.id} defaultOpen={tool.status === "running"}>
          <TraceCollapsibleTrigger>
            <TraceLine
              status={
                tool.status === "running"
                  ? "running"
                  : tool.status === "failed"
                    ? "error"
                    : undefined
              }
            >
              <TraceIcon>
                {tool.status === "running" ? (
                  <LoaderCircleIcon className="animate-spin" />
                ) : (
                  <TerminalIcon />
                )}
              </TraceIcon>
              <TraceTitle>{tool.name}</TraceTitle>
              <TraceDescription className="capitalize">
                {tool.status}
              </TraceDescription>
            </TraceLine>
          </TraceCollapsibleTrigger>
          {tool.args ? (
            <TraceCollapsibleContent>
              <CodeBlock size="sm" className="mt-1">
                <CodeBlockHeader>
                  <CodeBlockTitle>Arguments</CodeBlockTitle>
                  <CodeBlockCopyButton value={tool.args} />
                </CodeBlockHeader>
                <CodeBlockContent wrap>
                  {formatToolArgs(tool.args)}
                </CodeBlockContent>
              </CodeBlock>
            </TraceCollapsibleContent>
          ) : null}
        </TraceCollapsible>
      ))}
    </Trace>
  )
}

function formatToolArgs(raw: string) {
  try {
    return JSON.stringify(JSON.parse(raw), null, 2)
  } catch {
    return raw
  }
}
