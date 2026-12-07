import { SharedChatShell } from "@/features/analysis/components/shared-chat-shell"

type SharedConversationPageProps = {
  params: Promise<{ token: string }>
}

export default async function SharedConversationPage({
  params,
}: SharedConversationPageProps) {
  const { token } = await params
  return <SharedChatShell shareToken={token} />
}
