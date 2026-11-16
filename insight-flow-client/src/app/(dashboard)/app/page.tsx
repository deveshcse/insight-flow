"use client"

import { useState } from "react"

import { PromptComposer } from "@/components/prompt-composer"
import type { AskResponse } from "@/features/analysis/types"

export default function AppHomePage() {
  const [latest, setLatest] = useState<AskResponse | null>(null)
  const [conversationId, setConversationId] = useState<string | null>(null)

  return (
    <div className="flex flex-1 flex-col gap-4">
      <div className="min-h-0 flex-1 overflow-auto">
        {latest ? (
          <div className="mx-auto flex w-full max-w-3xl flex-col gap-4 px-1 py-4">
            <div className="space-y-1">
              <p className="text-xs uppercase tracking-wide text-muted-foreground">
                Question
              </p>
              <p className="text-sm text-foreground">{latest.question}</p>
            </div>
            <div className="space-y-1">
              <p className="text-xs uppercase tracking-wide text-muted-foreground">
                Answer
              </p>
              <p className="whitespace-pre-wrap text-sm leading-6 text-foreground">
                {latest.answer}
              </p>
            </div>
            {latest.plan_steps.length > 0 ? (
              <div className="space-y-2">
                <p className="text-xs uppercase tracking-wide text-muted-foreground">
                  Plan
                </p>
                <ol className="list-decimal space-y-1 pl-5 text-sm text-muted-foreground">
                  {latest.plan_steps.map((step) => (
                    <li key={step}>{step}</li>
                  ))}
                </ol>
              </div>
            ) : null}
            {latest.sql ? (
              <div className="space-y-2">
                <p className="text-xs uppercase tracking-wide text-muted-foreground">
                  SQL
                </p>
                <pre className="overflow-x-auto rounded-lg bg-muted px-3 py-2 text-xs text-foreground">
                  {latest.sql}
                </pre>
              </div>
            ) : null}
            {latest.steps.length > 0 ? (
              <div className="space-y-2">
                <p className="text-xs uppercase tracking-wide text-muted-foreground">
                  Agents
                </p>
                <ul className="space-y-1 text-sm text-muted-foreground">
                  {latest.steps.map((step, index) => (
                    <li key={`${step.agent}-${index}`}>
                      <span className="font-medium text-foreground">
                        {step.agent}
                      </span>
                      {" · "}
                      {step.status}
                      {step.detail ? ` · ${step.detail}` : ""}
                    </li>
                  ))}
                </ul>
              </div>
            ) : null}
            {latest.error ? (
              <p className="text-sm text-destructive">{latest.error}</p>
            ) : null}
          </div>
        ) : (
          <div className="flex h-full items-center justify-center px-4">
            <p className="max-w-md text-center text-sm text-muted-foreground">
              Attach a CSV, ask a question, and InsightFlow will run discovery,
              planning, SQL analysis, and a final answer.
            </p>
          </div>
        )}
      </div>
      <PromptComposer
        conversationId={conversationId}
        onAnswer={(response) => {
          setLatest(response)
          setConversationId(response.conversation_id)
        }}
      />
    </div>
  )
}
