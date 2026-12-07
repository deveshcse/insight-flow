"use client"

import { Link2Icon, LoaderCircleIcon, Share2Icon } from "lucide-react"

import { Button } from "@/components/ui/button"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import {
  useConversationShareActions,
  useConversationShareStatus,
} from "@/features/analysis/hooks/use-conversation-share"

type ConversationShareMenuProps = {
  conversationId: string
}

export function ConversationShareMenu({
  conversationId,
}: ConversationShareMenuProps) {
  const { data: status, isLoading } = useConversationShareStatus(conversationId)
  const { createShare, revokeShare } = useConversationShareActions(
    conversationId
  )
  const busy = createShare.isPending || revokeShare.isPending

  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <Button
          type="button"
          variant="outline"
          size="sm"
          className="gap-1.5"
          disabled={busy}
        >
          {busy ? (
            <LoaderCircleIcon className="size-3.5 animate-spin" />
          ) : (
            <Share2Icon className="size-3.5" />
          )}
          Share
        </Button>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end" className="w-56">
        <DropdownMenuLabel className="font-normal text-muted-foreground">
          {isLoading
            ? "Checking link…"
            : status?.active
              ? "Link is active — regenerate to copy"
              : "Create a link anyone can open"}
        </DropdownMenuLabel>
        <DropdownMenuSeparator />
        <DropdownMenuItem
          disabled={busy}
          onSelect={(event) => {
            event.preventDefault()
            createShare.mutate()
          }}
        >
          <Link2Icon className="size-3.5" />
          {status?.active ? "Regenerate & copy link" : "Copy share link"}
        </DropdownMenuItem>
        {status?.active ? (
          <DropdownMenuItem
            disabled={busy}
            variant="destructive"
            onSelect={(event) => {
              event.preventDefault()
              revokeShare.mutate()
            }}
          >
            Revoke link
          </DropdownMenuItem>
        ) : null}
      </DropdownMenuContent>
    </DropdownMenu>
  )
}
