"use client"

import { Fragment } from "react"
import {
  CheckIcon,
  CircleIcon,
  LoaderCircleIcon,
  SparklesIcon,
  TerminalIcon,
  XIcon,
} from "lucide-react"

import { Button } from "@/components/ui/button"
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
import type {
  HitlApproval,
  LiveStep,
  LiveToolCall,
} from "@/features/analysis/types"

type AgentTraceProps = {
  steps: LiveStep[]
  tools?: LiveToolCall[]
  statusLabel?: string | null
  pendingApproval?: HitlApproval | null
  approvalBusy?: boolean
  onApprove?: () => void
  onCancelApproval?: () => void
}

const STEP_TITLES: Record<string, string> = {
  data_prep: "Data prep",
  discovery: "Discovery",
  planner: "Planner",
  approval_gate: "Approval",
  csv_explorer: "CSV Explorer",
  critic: "Critic",
  synthesizer: "Synthesizer",
  bootstrap: "Bootstrap",
  agent: "Agent",
  schema_inspect: "Schema",
  run_readonly_sql: "SQL",
}

function stepStatus(
  status: LiveStep["status"]
): "running" | "error" | "pending" | undefined {
  if (status === "running" || status === "awaiting_approval") return "running"
  if (status === "failed") return "error"
  if (status === "pending") return "pending"
  return undefined
}

function formatRows(value: unknown) {
  const n = typeof value === "number" ? value : Number(value)
  if (!Number.isFinite(n)) return null
  return n.toLocaleString()
}

function stepDisplayName(name: string) {
  return STEP_TITLES[name] || name
}

function StepGlyph({ status }: { status: LiveStep["status"] }) {
  if (status === "running") {
    return <LoaderCircleIcon className="animate-spin" />
  }
  if (status === "awaiting_approval") {
    return <CircleIcon />
  }
  if (status === "failed") {
    return <XIcon />
  }
  if (status === "completed") {
    return <CheckIcon />
  }
  return <CircleIcon />
}

function ApprovalCard({
  approval,
  busy,
  onApprove,
  onCancel,
}: {
  approval: HitlApproval
  busy?: boolean
  onApprove?: () => void
  onCancel?: () => void
}) {
  const rows = formatRows(approval.metadata?.estimated_rows)
  const files = Array.isArray(approval.metadata?.files)
    ? (approval.metadata?.files as Array<{ filename?: string }>).length
    : null

  return (
    <div className="mt-2 space-y-3 rounded-md border border-border bg-muted/40 px-3 py-3">
      <div className="space-y-1">
        <p className="text-sm font-medium text-foreground">
          Approval required before analysis runs
        </p>
        <p className="text-sm text-muted-foreground">
          {approval.message ||
            "This analysis may take longer on the attached data. Approve to continue, or cancel."}
        </p>
        {(rows || files) && (
          <p className="text-xs text-muted-foreground">
            {rows ? `~${rows} profiled rows` : null}
            {rows && files ? " · " : null}
            {files ? `${files} file(s)` : null}
          </p>
        )}
      </div>
      <div className="flex flex-wrap gap-2">
        <Button
          type="button"
          size="sm"
          disabled={busy}
          onClick={onApprove}
        >
          Approve
        </Button>
        <Button
          type="button"
          size="sm"
          variant="outline"
          disabled={busy}
          onClick={onCancel}
        >
          Cancel
        </Button>
      </div>
    </div>
  )
}

function ToolRows({ tools }: { tools: LiveToolCall[] }) {
  return tools.map((tool) => (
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
  ))
}

export function AgentTrace({
  steps,
  tools = [],
  statusLabel,
  pendingApproval = null,
  approvalBusy = false,
  onApprove,
  onCancelApproval,
}: AgentTraceProps) {
  const hasSteps = steps.length > 0
  if (!hasSteps && !tools.length && !statusLabel && !pendingApproval) return null

  const hasExplorerStep = steps.some((s) => s.name === "csv_explorer")
  const showTools = tools.length > 0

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
        <Fragment key={step.name}>
          {/* If explorer row is missing, keep tool calls before synthesizer */}
          {showTools &&
          !hasExplorerStep &&
          step.name === "synthesizer" ? (
            <ToolRows tools={tools} />
          ) : null}
          <TraceLine
            status={stepStatus(step.status)}
            className={
              step.status === "running" || step.status === "awaiting_approval"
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
                : step.status === "awaiting_approval"
                  ? step.detail || "Waiting for approval"
                  : step.detail}
            </TraceDescription>
          </TraceLine>
          {pendingApproval && step.name === "approval_gate" ? (
            <ApprovalCard
              approval={pendingApproval}
              busy={approvalBusy}
              onApprove={onApprove}
              onCancel={onCancelApproval}
            />
          ) : null}
          {showTools && step.name === "csv_explorer" ? (
            <ToolRows tools={tools} />
          ) : null}
        </Fragment>
      ))}

      {pendingApproval &&
      !steps.some((s) => s.name === "approval_gate") ? (
        <ApprovalCard
          approval={pendingApproval}
          busy={approvalBusy}
          onApprove={onApprove}
          onCancel={onCancelApproval}
        />
      ) : null}

      {/* Tools only / tools with steps but neither explorer nor synthesizer yet */}
      {showTools &&
      (!hasSteps ||
        (!hasExplorerStep &&
          !steps.some((s) => s.name === "synthesizer"))) ? (
        <ToolRows tools={tools} />
      ) : null}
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
