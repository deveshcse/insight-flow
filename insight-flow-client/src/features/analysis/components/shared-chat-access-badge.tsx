import { Badge } from "@/components/ui/badge"

/** Fixed share-page header badge — ask + add-to-report are always on today. */
export function SharedChatAccessBadge() {
  return (
    <Badge variant="secondary" className="font-normal">
      Shared Chat: Ask and Add to report allowed
    </Badge>
  )
}
