"use client"

import { SparklesIcon } from "lucide-react"

import { Bubble, BubbleContent } from "@/components/ui/bubble"
import {
  Message,
  MessageAvatar,
  MessageContent,
  MessageFooter,
  MessageHeader,
} from "@/components/ui/message"
import { Avatar, AvatarFallback } from "@/components/ui/avatar"
import { AnalysisVisuals } from "@/features/analysis/components/analysis-visuals"
import { AssistantMarkdown } from "@/features/analysis/components/assistant-markdown"
import type { ChartSpec } from "@/features/analysis/types"
import { AnswerFeedbackButton } from "@/features/feedback/components/answer-feedback-button"

type AssistantMessageProps = {
  content: string
  charts?: ChartSpec[]
  streaming?: boolean
  question?: string | null
  conversationId?: string | null
  messageId?: string | null
  explorerCode?: string | null
  documentId?: string | null
  documentName?: string | null
  enableAddToReport?: boolean
  enableFeedback?: boolean
}

export function AssistantMessage({
  content,
  charts = [],
  streaming = false,
  question,
  conversationId,
  messageId,
  explorerCode,
  documentId,
  documentName,
  enableAddToReport = false,
  enableFeedback = false,
}: AssistantMessageProps) {
  const showFeedback =
    enableFeedback &&
    !streaming &&
    Boolean(conversationId) &&
    Boolean(messageId) &&
    Boolean(content.trim())

  return (
    <Message align="start">
      <MessageAvatar>
        <Avatar size="sm">
          <AvatarFallback className="bg-primary/10 text-primary">
            <SparklesIcon className="size-3.5" />
          </AvatarFallback>
        </Avatar>
      </MessageAvatar>
      <MessageContent>
        <MessageHeader>InsightFlow</MessageHeader>
        <Bubble variant="ghost" align="start" className="max-w-full">
          <BubbleContent className="w-full max-w-full">
            {content ? (
              <div className="relative">
                <AssistantMarkdown content={content} animateWords={streaming} />
                {streaming ? (
                  <span
                    aria-hidden
                    className="ml-0.5 inline-block h-4 w-1.5 animate-pulse bg-foreground/70 align-middle"
                  />
                ) : null}
              </div>
            ) : streaming ? (
              <p className="text-sm text-muted-foreground">
                <span className="shimmer">Writing answer…</span>
              </p>
            ) : null}
            {!streaming && charts.length > 0 ? (
              <AnalysisVisuals
                charts={charts}
                className="mt-3"
                question={question}
                conversationId={conversationId}
                messageId={messageId}
                explorerCode={explorerCode}
                documentId={documentId}
                documentName={documentName}
                enableAddToReport={enableAddToReport}
              />
            ) : null}
            {streaming && charts.length > 0 ? (
              <AnalysisVisuals
                charts={charts}
                className="mt-3 opacity-90"
                question={question}
                conversationId={conversationId}
                explorerCode={explorerCode}
                documentId={documentId}
                documentName={documentName}
                enableAddToReport={false}
              />
            ) : null}
          </BubbleContent>
        </Bubble>
        {showFeedback ? (
          <MessageFooter>
            <AnswerFeedbackButton
              conversationId={conversationId!}
              messageId={messageId!}
              question={question}
            />
          </MessageFooter>
        ) : null}
      </MessageContent>
    </Message>
  )
}

type UserMessageProps = {
  content: string
}

export function UserMessage({ content }: UserMessageProps) {
  return (
    <Message align="end">
      <MessageContent>
        <MessageHeader>You</MessageHeader>
        <Bubble variant="secondary" align="end">
          <BubbleContent>
            <p className="whitespace-pre-wrap text-sm leading-6">{content}</p>
          </BubbleContent>
        </Bubble>
      </MessageContent>
    </Message>
  )
}
