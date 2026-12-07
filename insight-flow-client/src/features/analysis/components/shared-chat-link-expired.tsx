"use client"

import Link from "next/link"

import { SiteLogo } from "@/components/site-logo"
import { apiErrorMessage } from "@/lib/api-error-message"

type SharedChatLinkExpiredProps = {
  error: unknown
}

function titleForShareError(message: string): string {
  const lower = message.toLowerCase()
  if (lower.includes("expired")) return "Share link expired"
  if (lower.includes("revoked")) return "Share link revoked"
  return "Share link expired"
}

function bodyForShareError(message: string): string {
  const lower = message.toLowerCase()
  if (lower.includes("revoked")) {
    return "The owner revoked this link. Ask them for a new share link."
  }
  if (lower.includes("expired")) {
    return "This share link has expired. Ask the owner for a new one."
  }
  if (lower.includes("not found")) {
    return "This share link is invalid or no longer valid. Ask the owner for a new one."
  }
  return "This share link has expired or been revoked. Ask the owner for a new one."
}

export function SharedChatLinkExpired({ error }: SharedChatLinkExpiredProps) {
  const detail = apiErrorMessage(error, "Share link expired")
  return (
    <div className="mx-auto flex h-full w-full max-w-lg flex-col justify-center gap-3 px-4">
      <SiteLogo />
      <h1 className="text-lg font-semibold">{titleForShareError(detail)}</h1>
      <p className="text-sm text-muted-foreground">{bodyForShareError(detail)}</p>
      <Link
        href="/"
        className="text-sm text-primary underline-offset-4 hover:underline"
      >
        Back to InsightFlow
      </Link>
    </div>
  )
}
